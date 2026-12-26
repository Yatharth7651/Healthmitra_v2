import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Literal, Optional, List, Dict, Any

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel, Field

from app.config import settings
from app.db.mongodb import get_database
from app.security.phi import protect_text_field, reveal_text_field
from app.security.rate_limit import llm_rate_limiter
from app.security.roles import get_current_user
from app.services.chat.clinical_fallback import DISCLAIMER_BY_LANG
from app.services.chat.prompts import is_emergency_text
from app.services.hospital_service import hospital_service
from app.services.llm_service import llm_service

logger = logging.getLogger(__name__)
router = APIRouter()

SupportedLang = Literal["en", "hi", "gu", "ta", "mr", "bn"]


class TriageInput(BaseModel):
    symptoms: str = Field(..., min_length=2, max_length=5000, description="Description of patient symptoms")
    language: SupportedLang = Field(default="en", description="Target language")
    age: Optional[int] = Field(default=None, ge=0, le=120)
    gender: Optional[str] = Field(default=None, max_length=32)
    duration: Optional[str] = Field(default=None, max_length=128)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)


class TriageOutput(BaseModel):
    id: Optional[str] = None
    urgency_level: Literal["EMERGENCY", "URGENT", "ROUTINE", "SELF_CARE"]
    urgency_color: Literal["red", "amber", "blue", "green"]
    is_emergency: bool
    title: str
    explanation: str
    immediate_actions: List[str]
    home_care: List[str]
    warning_signs: List[str]
    recommended_specialist: str
    emergency_contact: str
    disclaimer: str
    ai_provider: str = "deterministic_rules"
    fallback_used: bool = False
    nearby_hospitals: List[Dict[str, Any]] = Field(default_factory=list)


# Merged urgent/self-care deterministic keywords (from Original 60+ rule DB + Upgraded)
URGENT_KEYWORDS = [
    "high fever", "103", "104", "persistent fever", "vomiting blood", "blood in stool",
    "blood in cough", "severe abdominal", "acute pain", "severe diarrhea", "dehydration",
    "deep cut", "fracture", "sudden vision loss", "blurred vision", "ear pain", "eye pain",
    "burning urination", "palpitations", "weight loss", "night sweats", "chest tightness",
    "तेज बुखार", "गंभीर पेट दर्द", "तेज दर्द", "पेशाब में जलन",
    "ઊંચો તાવ", "તીવ્ર તાવ", "સખત પેટનો દુખાવો", "તીવ્ર દર્દ", "પેશાબ બળે",
    "तीव्र ताप", "तीव्र पोटदुखी", "जास्त वेदना",
    "கடுமையான காய்ச்சல்", "கடுமையான வயிற்று வலி", "அதிக வலி",
]

SELF_CARE_KEYWORDS = [
    "common cold", "mild cold", "cold", "runny nose", "sneezing", "mild headache",
    "mild fever", "low fever", "sore throat", "mild cough", "acidity", "gas",
    "bloating", "constipation", "minor cut", "insomnia", "stress", "body ache", "muscle pain",
    "सर्दी", "जुकाम", "हल्का बुखार", "एसिडिटी", "गैस", "कब्ज",
    "શરદી", "સળેખમ", "હળવો તાવ", "એસિડિટી", "ગેસ", "કબજિયાત",
    "सौम्य ताप", "अपचन", "सर्दी", "लहान डोकेदुखी",
    "லேசான காய்ச்சல்", "சளி", "தொண்டை வலி", "அமிலத்தன்மை",
]

LOC_STRINGS: Dict[str, Dict[str, Any]] = {
    "EMERGENCY": {
        "title": {
            "en": "Immediate Emergency Medical Attention Required",
            "hi": "तत्काल आपातकालीन चिकित्सा सहायता आवश्यक",
            "gu": "તાત્કાલિક ઇમરજન્સી તબીબી સહાય જરૂરી",
            "mr": "तातडीची वैद्यकीय आपत्कालीन मदत आवश्यक",
            "ta": "உடனடி அவசர மருத்துவ உதவி தேவை",
            "bn": "অবিলম্বে জরুরি চিকিৎসার প্রয়োজন",
        },
        "explanation": {
            "en": "These symptoms indicate a potentially life-threatening emergency. Call 108 or 112 immediately and go to the nearest emergency department without delay.",
            "hi": "ये लक्षण किसी गंभीर चिकित्सीय आपात स्थिति का संकेत हो सकते हैं। कृपया तुरंत 108 या 112 पर कॉल करें और निकटतम आपातकालीन अस्पताल जाएं।",
            "gu": "આ લક્ષણો ગંભીર તબીબી કટોકટી દર્શાવી શકે છે. વિલંબ કર્યા વગર તરત 108 અથવા 112 પર કૉલ કરો અને નજીકની ઇમરજન્સી હોસ્પિટલ પહોંચો.",
            "mr": "ही लक्षणे गंभीर वैद्यकीय आपत्कालीन स्थिती दर्शवू शकतात. कृपया तात्काळ 108 किंवा 112 वर कॉल करा आणि जवळच्या रुग्णालयात जा.",
            "ta": "இந்த அறிகுறிகள் உயிருக்கு ஆபத்தான அவசரநிலையைக் குறிக்கலாம். உடனடியாக 108 அல்லது 112 அழைத்து அருகிலுள்ள அவசர சிகிச்சைப் பிரிவிற்குச் செல்லவும்.",
            "bn": "এই লক্ষণগুলি একটি সম্ভাব্য জরুরি অবস্থার ইঙ্গিত দিতে পারে। অবিলম্বে ১০৮ বা ১১২ নম্বরে কল করুন।",
        },
        "actions": {
            "en": ["Call emergency ambulance 108 or 112 immediately", "Do not drive yourself; ask family or bystanders for help", "Keep the person calm, seated or lying safely with open airway"],
            "hi": ["तुरंत 108 या 112 एम्बुलेंस को कॉल करें", "स्वयं वाहन न चलाएं; परिवार या आसपास के लोगों की मदद लें", "रोगी को शांत और आरामदायक स्थिति में रखें"],
            "gu": ["તરત જ 108 અથવા 112 એમ્બ્યુલન્સને કૉલ કરો", "જાતે વાહન ન ચલાવો; કુટુંબ કે પડોશીની મદદ લો", "દર્દીને શાંત અને હવા-ઉજાસવાળી જગ્યાએ સુરક્ષિત રાખો"],
            "mr": ["तात्काळ 108 किंवा 112 रुग्णवाहिकेला कॉल करा", "स्वतः वाहन चालवू नका; इतरांची मदत घ्या", "रुग्णाला शांत व सुरक्षित स्थितीत ठेवा"],
            "ta": ["உடனடியாக 108 அல்லது 112 ஆம்புலன்ஸை அழைக்கவும்", "நீங்களே வாகனம் ஓட்ட வேண்டாம்", "நோயாளியை அமைதியாகவும் பாதுகாப்பாகவும் வைத்திருங்கள்"],
            "bn": ["অবিলম্বে ১০৮ বা ১১২ এ কল করুন", "নিজে গাড়ি চালাবেন না", "রোগীকে শান্ত ও নিরাপদ রাখুন"],
        },
        "home_care": {
            "en": ["Do NOT delay emergency care for home remedies"],
            "hi": ["घरेलू उपचार के लिए आपातकालीन देखभाल में देरी न करें"],
            "gu": ["ઘરેલું ઉપચારમાં સમય બગાડ્યા વિના તાત્કાલિક હોસ્પિટલ પહોંચો"],
            "mr": ["घरगुती उपायांसाठी तातडीच्या उपचारांना उशीर करू नका"],
            "ta": ["வீட்டு வைத்தியத்திற்காக அவசர சிகிச்சையைத் தாமதிக்க வேண்டாம்"],
            "bn": ["ঘরোয়া প্রতিকারের জন্য জরুরি চিকিৎসা বিলম্ব করবেন না"],
        },
        "warnings": ["Loss of consciousness", "Severe shortness of breath or bluish lips", "Uncontrolled bleeding or chest pain"],
        "specialist": "Emergency Medicine / ICU",
    },
    "URGENT": {
        "title": {
            "en": "Same-Day Medical Evaluation Recommended",
            "hi": "आज ही डॉक्टर से जांच कराने की सलाह",
            "gu": "તે જ દિવસે ડૉક્ટરની તપાસ જરૂરી",
            "mr": "आजच डॉक्टरांची तपासणी आवश्यक",
            "ta": "இன்றே மருத்துவப் பரிசோதனை பரிந்துரைக்கப்படுகிறது",
            "bn": "একই দিনে চিকিৎসকের পরামর্শ নিন",
        },
        "explanation": {
            "en": "Your symptoms suggest an acute concern that should be examined by a qualified doctor within 12–24 hours to prevent complications.",
            "hi": "आपके लक्षण ऐसी समस्या की ओर संकेत करते हैं जिसकी 12–24 घंटों के भीतर योग्य डॉक्टर से जांच कराना उचित है।",
            "gu": "તમારા લક્ષણો એવી તીવ્ર સમસ્યા સૂચવે છે જેના માટે 12–24 કલાકમાં લાયકાત ધરાવતા ડૉક્ટર પાસે તપાસ કરાવવી હિતાવહ છે.",
            "mr": "तुमच्या लक्षणांसाठी 12–24 तासांच्या आत पात्र डॉक्टरांकडून तपासणी करून घेणे आवश्यक आहे.",
            "ta": "உங்கள் அறிகுறிகளுக்கு 12–24 மணி நேரத்திற்குள் தகுதியான மருத்துவரைச் சந்திப்பது அவசியம்.",
            "bn": "আপনার লক্ষণগুলির জন্য ১২–২৪ ঘণ্টার মধ্যে ডাক্তারের পরামর্শ নেওয়া উচিত।",
        },
        "actions": {
            "en": ["Visit your nearest PHC, CHC, or clinic today", "Stay hydrated with clean water or ORS", "Track temperature and symptom changes"],
            "hi": ["आज ही निकटतम PHC/CHC या क्लिनिक जाएं", "स्वच्छ पानी या ORS पीते रहें", "बुखार और लक्षणों में बदलाव पर नजर रखें"],
            "gu": ["આજે જ નજીકના PHC/CHC અથવા ક્લિનિકમાં તપાસ કરાવો", "સ્વચ્છ પાણી અથવા ORS લેતા રહો", "તાપમાન અને લક્ષણોની નોંધ રાખો"],
            "mr": ["आजच जवळच्या PHC/CHC किंवा क्लिनिकमध्ये जा", "स्वच्छ पाणी किंवा ORS घेत राहा", "ताप व लक्षणांच्या बदलांची नोंद ठेवा"],
            "ta": ["இன்றே அருகிலுள்ள PHC/CHC அல்லது மருத்துவமனைக்குச் செல்லவும்", "சுத்தமான நீர் அல்லது ORS குடிக்கவும்", "காய்ச்சல் மற்றும் அறிகுறி மாற்றங்களைக் கண்காணிக்கவும்"],
            "bn": ["আজই নিকটস্থ PHC বা ক্লিনিকে যান", "পরিষ্কার জল বা ORS পান করুন", "তাপমাত্রা ও লক্ষণ পর্যবেক্ষণ করুন"],
        },
        "home_care": {
            "en": ["Rest well and avoid heavy, oily, or spicy foods"],
            "hi": ["पूरा आराम करें और भारी या तला-भुना भोजन न लें"],
            "gu": ["પૂરતો આરામ કરો અને ભારે કે તીખો ખોરાક ટાળો"],
            "mr": ["पुरेशी विश्रांती घ्या आणि जड व तिखट अन्न टाळा"],
            "ta": ["நன்கு ஓய்வெடுக்கவும்; கனமான அல்லது காரமான உணவுகளைத் தவிர்க்கவும்"],
            "bn": ["পর্যাপ্ত বিশ্রাম নিন এবং ভারী খাবার এড়িয়ে চলুন"],
        },
        "warnings": ["Fever above 103°F", "Inability to keep fluids down", "Worsening severe pain or confusion"],
        "specialist": "General Physician / Medical Officer",
    },
    "SELF_CARE": {
        "title": {
            "en": "Mild Symptoms — Home Care & Monitoring",
            "hi": "हल्के लक्षण — घरेलू देखभाल और निगरानी",
            "gu": "હળવા લક્ષણો — ઘરેલું કાળજી અને નિરીક્ષણ",
            "mr": "सौम्य लक्षणे — घरगुती काळजी व निरीक्षण",
            "ta": "லேசான அறிகுறிகள் — வீட்டுப் பராமரிப்பு மற்றும் கண்காணிப்பு",
            "bn": "হালকা লক্ষণ — ঘরোয়া যত্ন ও পর্যবেক্ষণ",
        },
        "explanation": {
            "en": "Your described symptoms appear mild and suitable for supportive home care. Monitor closely and visit a clinic if they persist beyond 2–3 days or worsen.",
            "hi": "आपके लक्षण हल्के प्रतीत होते हैं और सामान्य घरेलू देखभाल से राहत मिल सकती है। यदि 2–3 दिनों में सुधार न हो तो डॉक्टर को दिखाएं।",
            "gu": "તમારા લક્ષણો હળવા જણાય છે અને ઘરેલું કાળજીથી રાહત મળી શકે છે. જો 2–3 દિવસમાં સુધારો ન થાય તો ડૉક્ટરનો સંપર્ક કરો.",
            "mr": "तुमची लक्षणे सौम्य वाटतात आणि घरगुती काळजीने आराम मिळू शकतो. 2–3 दिवसांत सुधारणा न झाल्यास डॉक्टरांना भेटा.",
            "ta": "உங்கள் அறிகுறிகள் லேசானவையாகத் தெரிகின்றன. 2–3 நாட்களில் குணமடையாவிட்டால் மருத்துவரை அணுகவும்.",
            "bn": "আপনার লক্ষণগুলি হালকা বলে মনে হচ্ছে। ২–৩ দিনে উন্নতি না হলে ডাক্তার দেখান।",
        },
        "actions": {
            "en": ["Rest adequately for 2–3 days", "Drink warm fluids, water, or ORS", "Do not self-medicate with antibiotics without a prescription"],
            "hi": ["2–3 दिन पर्याप्त आराम करें", "गुनगुना पानी, सूप या ORS पिएं", "डॉक्टर के बिना एंटीबायोटिक्स न लें"],
            "gu": ["2–3 દિવસ પૂરતો આરામ કરો", "ગરમ પાણી, સૂપ અથવા ORS પીવો", "ડૉક્ટરની સલાહ વિના એન્ટિબાયોટિક્સ ન લો"],
            "mr": ["2–3 दिवस पुरेशी विश्रांती घ्या", "कोमट पाणी, सूप किंवा ORS घ्या", "डॉक्टरांच्या सल्ल्याशिवाय अँटीबायोटिक्स घेऊ नका"],
            "ta": ["2–3 நாட்கள் நன்கு ஓய்வெடுக்கவும்", "வெதுவெதுப்பான நீர், சூப் அல்லது ORS குடிக்கவும்", "மருத்துவர் பரிந்துரையின்றி ஆன்டிபயாடிக் மருந்துகளை எடுக்க வேண்டாம்"],
            "bn": ["২–৩ দিন পর্যাপ্ত বিশ্রাম নিন", "উষ্ণ জল বা ORS পান করুন", "প্রেসক্রিপশন ছাড়া অ্যান্টিবায়োটিক খাবেন না"],
        },
        "home_care": {
            "en": ["Light home-cooked meals and proper hand hygiene"],
            "hi": ["हल्का घर का बना भोजन और स्वच्छता रखें"],
            "gu": ["હળવો ઘરનો ખોરાક લો અને હાથની સ્વચ્છતા જાળવો"],
            "mr": ["हलके घरचे अन्न घ्या आणि स्वच्छता राखा"],
            "ta": ["இலகுவான வீட்டு உணவு மற்றும் கை சுகாதாரத்தைப் பின்பற்றவும்"],
            "bn": ["হালকা বাড়ির খাবার খান ও পরিষ্কার থাকুন"],
        },
        "warnings": ["High persistent fever", "Difficulty breathing", "Severe pain or unusual rash"],
        "specialist": "General Physician (if no improvement in 2–3 days)",
    },
    "ROUTINE": {
        "title": {
            "en": "Routine Medical Consultation Recommended",
            "hi": "सामान्य चिकित्सकीय परामर्श की सलाह",
            "gu": "નિયમિત તબીબી સલાહ લેવી હિતાવહ",
            "mr": "नियमित वैद्यकीय सल्ला घेण्याची शिफारस",
            "ta": "வழக்கமான மருத்துவ ஆலோசனை பரிந்துரைக்கப்படுகிறது",
            "bn": "নিয়মিত চিকিৎসা পরামর্শের সুপারিশ",
        },
        "explanation": {
            "en": "Based on your description, scheduling a routine OPD visit with a qualified physician is recommended for accurate evaluation and safe treatment.",
            "hi": "आपके विवरण के आधार पर सटीक मूल्यांकन और सुरक्षित उपचार के लिए योग्य डॉक्टर से सामान्य OPD परामर्श की सलाह दी जाती है।",
            "gu": "તમારી વિગતોના આધારે સચોટ મૂલ્યાંકન અને સુરક્ષિત સારવાર માટે નજીકના PHC અથવા ડૉક્ટર પાસે નિયમિત OPD તપાસ કરાવવાની સલાહ છે.",
            "mr": "तुमच्या वर्णनानुसार अचूक तपासणी व सुरक्षित उपचारासाठी पात्र डॉक्टरांकडे नियमित OPD भेट घ्या.",
            "ta": "துல்லியமான பரிசோதனைக்கும் பாதுகாப்பான சிகிச்சைக்கும் தகுதியான மருத்துவரைச் சந்திக்கப் பரிந்துரைக்கப்படுகிறது.",
            "bn": "সঠিক মূল্যায়ন ও নিরাপদ চিকিৎসার জন্য একজন যোগ্য চিকিৎসকের সাথে দেখা করুন।",
        },
        "actions": {
            "en": ["Schedule a routine visit at your nearest PHC or clinic", "Note symptom duration and any medicines you currently take", "Avoid unprescribed medications"],
            "hi": ["निकटतम PHC या क्लिनिक में सामान्य जांच तय करें", "लक्षणों की अवधि और वर्तमान दवाओं की सूची साथ रखें", "बिना सलाह के दवा न लें"],
            "gu": ["નજીકના PHC કે ક્લિનિકમાં OPD તપાસ કરાવો", "લક્ષણોનો સમયગાળો અને હાલની દવાઓની યાદી સાથે રાખો", "સલાહ વિના દવા ન લો"],
            "mr": ["जवळच्या PHC किंवा क्लिनिकमध्ये OPD भेट घ्या", "लक्षणांचा कालावधी व सध्याच्या औषधांची नोंद ठेवा", "सल्ल्याशिवाय औषधे घेऊ नका"],
            "ta": ["அருகிலுள்ள PHC அல்லது கிளினிக்கில் ஆலோசனை பெறுங்கள்", "அறிகுறிகளின் கால அளவையும் தற்போதைய மருந்துகளையும் குறித்து வைக்கவும்", "மருத்துவர் ஆலோசனையின்றி மருந்துகளை எடுக்க வேண்டாம்"],
            "bn": ["নিকটস্থ PHC বা ক্লিনিকে দেখান", "লক্ষণের সময়কাল ও ওষুধের তালিকা রাখুন", "পরামর্শ ছাড়া ওষুধ খাবেন না"],
        },
        "home_care": {
            "en": ["Stay hydrated, eat balanced meals, and rest well"],
            "hi": ["पर्याप्त पानी पिएं, संतुलित आहार लें और आराम करें"],
            "gu": ["પૂરતું પાણી પીવો, સંતુલિત આહાર લો અને આરામ કરો"],
            "mr": ["पुरेसे पाणी प्या, संतुलित आहार घ्या व विश्रांती घ्या"],
            "ta": ["போதுமான நீர் அருந்தவும், சமச்சீர் உணவு மற்றும் ஓய்வு எடுக்கவும்"],
            "bn": ["পর্যাপ্ত জল পান করুন ও বিশ্রাম নিন"],
        },
        "warnings": ["Sudden high fever", "Shortness of breath or chest discomfort", "Severe worsening weakness"],
        "specialist": "General Physician / Internal Medicine",
    },
}


def generate_clinical_triage(
    symptoms: str,
    language: str = "en",
    age: Optional[int] = None,
    gender: Optional[str] = None,
    duration: Optional[str] = None,
    fallback_used: bool = False,
) -> TriageOutput:
    """Deterministic multi-language triage decision engine (en, hi, gu, mr, ta, bn)."""
    text = (symptoms or "").lower().strip()
    lang = language if language in ("en", "hi", "gu", "mr", "ta", "bn") else "en"

    if is_emergency_text(symptoms):
        tier, color, is_em = "EMERGENCY", "red", True
    elif any(kw in text for kw in URGENT_KEYWORDS):
        tier, color, is_em = "URGENT", "amber", False
    elif any(kw in text for kw in SELF_CARE_KEYWORDS):
        tier, color, is_em = "SELF_CARE", "green", False
    else:
        tier, color, is_em = "ROUTINE", "blue", False

    loc = LOC_STRINGS[tier]
    explanation = loc["explanation"].get(lang, loc["explanation"]["en"])
    if duration:
        explanation = f"{explanation} (Duration reported: {duration})"

    return TriageOutput(
        urgency_level=tier,
        urgency_color=color,
        is_emergency=is_em,
        title=loc["title"].get(lang, loc["title"]["en"]),
        explanation=explanation,
        immediate_actions=loc["actions"].get(lang, loc["actions"]["en"]),
        home_care=loc["home_care"].get(lang, loc["home_care"]["en"]),
        warning_signs=loc["warnings"],
        recommended_specialist=loc["specialist"],
        emergency_contact="108 (Ambulance) / 112 (Emergency) / 104 (Helpline)",
        disclaimer=DISCLAIMER_BY_LANG.get(lang, DISCLAIMER_BY_LANG["en"]),
        ai_provider="safety_rules" if is_em else "deterministic_rules",
        fallback_used=fallback_used,
    )


async def _find_nearby_safe(lat: Optional[float], lng: Optional[float]) -> List[Dict[str, Any]]:
    if lat is None or lng is None:
        return []
    try:
        res = await hospital_service.find_nearby(
            latitude=lat, longitude=lng, radius_km=50, include_external=False, limit=5
        )
        return res.get("hospitals", [])[:5]
    except Exception as exc:
        logger.warning(f"Optional nearby hospital lookup skipped: {exc}")
        return []


@router.post("/check", response_model=TriageOutput)
async def check_symptoms(
    triage_in: TriageInput,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
    _: None = Depends(llm_rate_limiter),
):
    """Assess symptoms with pre- and post-LLM deterministic safety guardrails and save history."""
    user_id = str(current_user["_id"])
    result: Optional[TriageOutput] = None

    # 1. Pre-LLM deterministic emergency bypass (zero latency, maximum safety)
    if is_emergency_text(triage_in.symptoms):
        result = generate_clinical_triage(
            symptoms=triage_in.symptoms,
            language=triage_in.language,
            age=triage_in.age,
            gender=triage_in.gender,
            duration=triage_in.duration,
            fallback_used=False,
        )

    # 2. Live Groq LLM reasoning (if configured and non-emergency)
    if result is None and settings.GROQ_API_KEY and llm_service.client is not None:
        prompt = f"""You are HealthMitra's preliminary symptom triage assistant for India.
Symptoms: "{triage_in.symptoms}"
Language: {triage_in.language}
Patient context: Age={triage_in.age or 'unspecified'}, Gender={triage_in.gender or 'unspecified'}, Duration={triage_in.duration or 'unspecified'}

Classify urgency into ONE of: EMERGENCY, URGENT, ROUTINE, SELF_CARE.
NEVER present this as a confirmed diagnosis. Respond ONLY with valid JSON:
{{
  "urgency_level": "EMERGENCY|URGENT|ROUTINE|SELF_CARE",
  "urgency_color": "red|amber|blue|green",
  "is_emergency": false,
  "title": "Short title in {triage_in.language}",
  "explanation": "Clear empathetic guidance in {triage_in.language}",
  "immediate_actions": ["Step 1", "Step 2"],
  "home_care": ["Tip 1", "Tip 2"],
  "warning_signs": ["Warning 1", "Warning 2"],
  "recommended_specialist": "Appropriate specialist",
  "emergency_contact": "108 / 112 / 104",
  "disclaimer": "{DISCLAIMER_BY_LANG.get(triage_in.language, DISCLAIMER_BY_LANG['en'])}"
}}"""
        for model_name in settings.groq_model_chain:
            try:
                completion = await asyncio.wait_for(
                    llm_service.client.chat.completions.create(
                        messages=[{"role": "user", "content": prompt}],
                        model=model_name,
                        max_tokens=600,
                        response_format={"type": "json_object"},
                    ),
                    timeout=10.0,
                )
                raw_text = completion.choices[0].message.content
                parsed = json.loads(raw_text)
                parsed["ai_provider"] = f"groq:{model_name}"
                parsed["fallback_used"] = False
                validated = TriageOutput.model_validate(parsed)
                # Post-LLM safety override: never downgrade deterministic red flags
                if is_emergency_text(triage_in.symptoms) and not validated.is_emergency:
                    validated = generate_clinical_triage(
                        triage_in.symptoms, triage_in.language, triage_in.age, triage_in.gender, triage_in.duration
                    )
                result = validated
                break
            except Exception as exc:
                logger.warning(f"Groq triage failed on {model_name}: {exc}")

    # 3. Deterministic fallback if Groq is unconfigured or failed
    if result is None:
        result = generate_clinical_triage(
            symptoms=triage_in.symptoms,
            language=triage_in.language,
            age=triage_in.age,
            gender=triage_in.gender,
            duration=triage_in.duration,
            fallback_used=bool(settings.GROQ_API_KEY),
        )

    # 4. Attach optional nearby hospitals
    nearby = await _find_nearby_safe(triage_in.latitude, triage_in.longitude)
    result.nearby_hospitals = nearby

    # 5. Persist encrypted record to triage_records (merged from Original)
    if db is not None:
        try:
            doc = {
                "user_id": user_id,
                "symptoms": protect_text_field(triage_in.symptoms),
                "language": triage_in.language,
                "age": triage_in.age,
                "gender": triage_in.gender,
                "duration": triage_in.duration,
                "urgency_level": result.urgency_level,
                "urgency_color": result.urgency_color,
                "is_emergency": result.is_emergency,
                "title": result.title,
                "explanation": protect_text_field(result.explanation),
                "recommended_specialist": result.recommended_specialist,
                "ai_provider": result.ai_provider,
                "fallback_used": result.fallback_used,
                "created_at": datetime.now(timezone.utc),
            }
            ins = await db["triage_records"].insert_one(doc)
            result.id = str(ins.inserted_id)
        except Exception as exc:
            logger.warning(f"Failed to persist triage record: {exc}")

    return result


@router.get("/history")
async def get_triage_history(
    limit: int = Query(30, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Return authenticated user's saved symptom triage assessments (most recent first)."""
    user_id = str(current_user["_id"])
    cursor = db["triage_records"].find({"user_id": user_id}).sort("created_at", -1).limit(limit)
    docs = await cursor.to_list(length=limit)
    items = []
    for d in docs:
        items.append({
            "id": str(d["_id"]),
            "symptoms": reveal_text_field(d.get("symptoms", "")),
            "language": d.get("language", "en"),
            "duration": d.get("duration"),
            "urgency_level": d.get("urgency_level"),
            "urgency_color": d.get("urgency_color"),
            "is_emergency": d.get("is_emergency", False),
            "title": d.get("title", ""),
            "explanation": reveal_text_field(d.get("explanation", "")),
            "recommended_specialist": d.get("recommended_specialist", ""),
            "ai_provider": d.get("ai_provider", "deterministic_rules"),
            "created_at": d["created_at"].isoformat() if isinstance(d.get("created_at"), datetime) else str(d.get("created_at", "")),
        })
    return {"records": items, "total": len(items)}


@router.delete("/{record_id}")
async def delete_triage_record(
    record_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    if not ObjectId.is_valid(record_id):
        raise HTTPException(status_code=400, detail="Invalid triage record ID")
    user_id = str(current_user["_id"])
    res = await db["triage_records"].delete_one({"_id": ObjectId(record_id), "user_id": user_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Triage record not found")
    return {"message": "Triage record deleted"}
