from typing import Dict, Any

DISCLAIMER_BY_LANG = {
    "en": "This is preliminary health guidance only — NOT a confirmed medical diagnosis. Always consult a qualified doctor. In emergencies, dial 108 or 112.",
    "hi": "यह केवल प्रारंभिक स्वास्थ्य मार्गदर्शन है — यह कोई पुष्ट चिकित्सा निदान नहीं है। कृपया योग्य डॉक्टर से सलाह लें। आपात स्थिति में 108 या 112 पर कॉल करें।",
    "gu": "આ માત્ર પ્રાથમિક સ્વાસ્થ્ય માર્ગદર્શન છે — આ કોઈ ચોક્કસ તબીબી નિદાન નથી. હંમેશા લાયકાત ધરાવતા ડૉક્ટરની સલાહ લો. કટોકટીમાં 108 અથવા 112 પર કૉલ કરો.",
    "mr": "ही केवळ प्राथमिक आरोग्य माहिती आहे — हे निश्चित वैद्यकीय निदान नाही. नेहमी पात्र डॉक्टरांचा सल्ला घ्या. आपत्कालीन परिस्थितीत 108 किंवा 112 वर कॉल करा.",
    "ta": "இது ஆரம்பகட்ட சுகாதார வழிகாட்டுதல் மட்டுமே — இது உறுதியான மருத்துவ நோய் கண்டறிதல் அல்ல. எப்போதும் தகுதியான மருத்துவரை அணுகவும். அவசரத்திற்கு 108 அல்லது 112 அழைக்கவும்.",
    "bn": "এটি শুধুমাত্র প্রাথমিক স্বাস্থ্য পরামর্শ — এটি কোনো নিশ্চিত রোগ নির্ণয় নয়। সর্বদা যোগ্য চিকিৎসকের পরামর্শ নিন। জরুরি অবস্থায় ১০৮ বা ১১২ নম্বরে কল করুন।",
}


def _norm_lang(language: str) -> str:
    l = (language or "en").lower().strip()
    mapping = {
        "english": "en", "en": "en",
        "hindi": "hi", "hi": "hi",
        "gujarati": "gu", "gu": "gu",
        "marathi": "mr", "mr": "mr",
        "tamil": "ta", "ta": "ta",
        "bengali": "bn", "bn": "bn",
    }
    return mapping.get(l, "en")


def get_emergency_response(language: str) -> Dict[str, Any]:
    lang = _norm_lang(language)
    data = {
        "gu": {
            "response": (
                "⚠️ આ લક્ષણો તાકીદની તબીબી કટોકટી હોઈ શકે છે.\n\n"
                "1. **તરત જ 108 / 112 પર કૉલ કરો**: વિલંબ કર્યા વિના એમ્બ્યુલન્સ બોલાવો.\n"
                "2. **જાતે વાહન ન ચલાવો**: કુટુંબ અથવા નજીકના લોકોની મદદ લો.\n"
                "3. **દર્દીને શાંત અને સુરક્ષિત રાખો**: હવા-ઉજાસવાળી જગ્યાએ આરામદાયક સ્થિતિમાં રાખો.\n\n"
                + DISCLAIMER_BY_LANG["gu"]
            ),
            "ai_diagnosis": "કટોકટી સંભવિત (Medical Emergency Alert)",
            "recommended_action": "૧૦૮ અથવા ૧૧૨ પર તાત્કાલિક કૉલ કરો",
        },
        "hi": {
            "response": (
                "⚠️ ये लक्षण गंभीर चिकित्सीय आपात स्थिति का संकेत हो सकते हैं।\n\n"
                "1. **तुरंत 108 / 112 पर कॉल करें**: बिना देरी किए एम्बुलेंस बुलाएं।\n"
                "2. **खुद गाड़ी न चलाएं**: परिवार या आसपास के लोगों की मदद लें।\n"
                "3. **रोगी को शांत और सुरक्षित रखें**: हवादार स्थान पर आराम से बैठाएं या लिटाएं।\n\n"
                + DISCLAIMER_BY_LANG["hi"]
            ),
            "ai_diagnosis": "आपातकालीन स्थिति (Medical Emergency)",
            "recommended_action": "तुरंत 108 या 112 पर कॉल करें",
        },
        "mr": {
            "response": (
                "⚠️ ही लक्षणे गंभीर वैद्यकीय आपत्कालीन स्थिती दर्शवू शकतात.\n\n"
                "1. **तात्काळ 108 / 112 वर कॉल करा**: वेळ न दवडता रुग्णवाहिका बोलवा.\n"
                "2. **स्वतः वाहन चालवू नका**: कुटुंबीय किंवा जवळच्या व्यक्तींची मदत घ्या.\n"
                "3. **रुग्णाला शांत ठेवा**: मोकळ्या हवेच्या ठिकाणी आरामदायी स्थितीत ठेवा.\n\n"
                + DISCLAIMER_BY_LANG["mr"]
            ),
            "ai_diagnosis": "वैद्यकीय आपत्कालीन स्थिती (Medical Emergency)",
            "recommended_action": "तात्काळ 108 किंवा 112 वर कॉल करा",
        },
        "ta": {
            "response": (
                "⚠️ இந்த அறிகுறிகள் தீவிர மருத்துவ அவசரநிலையைக் குறிக்கலாம்.\n\n"
                "1. **உடனடியாக 108 / 112 அழைக்கவும்**: தாமதிக்காமல் ஆம்புலன்ஸை அழைக்கவும்.\n"
                "2. **நீங்களே வாகனம் ஓட்ட வேண்டாம்**: குடும்பத்தினர் அல்லது அருகிலுள்ளவர்களின் உதவியைப் பெறுங்கள்.\n"
                "3. **நோயாளியை அமைதியாக வைத்திருங்கள்**: காற்றோட்டமான இடத்தில் வசதியாக அமர வைக்கவும்.\n\n"
                + DISCLAIMER_BY_LANG["ta"]
            ),
            "ai_diagnosis": "மருத்துவ அவசரநிலை (Medical Emergency)",
            "recommended_action": "உடனடியாக 108 அல்லது 112 அழைக்கவும்",
        },
        "en": {
            "response": (
                "⚠️ These symptoms may indicate a potentially life-threatening medical emergency.\n\n"
                "1. **Call 108 or 112 Immediately**: Request emergency ambulance transport without delay.\n"
                "2. **Do Not Drive Yourself**: Ask a family member or bystander for immediate help.\n"
                "3. **Keep the Person Calm & Safe**: Position comfortably with an open airway until paramedics arrive.\n\n"
                + DISCLAIMER_BY_LANG["en"]
            ),
            "ai_diagnosis": "Potential Medical Emergency",
            "recommended_action": "Call 108 or 112 immediately and seek emergency hospital care",
        },
    }
    chosen = data.get(lang, data["en"])
    return {
        **chosen,
        "confidence": 1.0,
        "should_escalate": True,
        "provider": "safety_rules",
        "model_used": None,
        "fallback_used": False,
        "disclaimer": DISCLAIMER_BY_LANG.get(lang, DISCLAIMER_BY_LANG["en"]),
    }


def get_clinical_fallback_response(query: str, language: str) -> Dict[str, Any]:
    """Deterministic multilingual clinical guidance across en, hi, gu, mr, ta when Groq is unavailable."""
    text = (query or "").lower()
    lang = _norm_lang(language)

    # 1. Fever & Headache
    if any(k in text for k in [
        "fever", "headache", "temperature", "bodyache",
        "बुखार", "सिरदर्द", "ताप", "डोकेदुखी", "તાવ", "માથ", "કપાળ", "காய்ச்சல்", "தலைவலி"
    ]):
        responses = {
            "gu": ("વાયરલ તાવ કે માથાના દુખાવામાં નીચેની પ્રાથમિક કાળજી મદદરૂપ થાય છે:\n\n1. **પૂરતો આરામ**: શરીરને રિકવર થવા માટે ઊંઘ અને આરામ આપો.\n2. **પ્રવાહી**: ઉકાળેલું પાણી, ORS, નાળિયેર પાણી અથવા સૂપ પીવો.\n3. **ઠંડા પોતા**: વધુ તાવ હોય તો કપાળ પર સામાન્ય પાણીના પોતા મૂકો.\n4. **હળવો ખોરાક**: ખીચડી અથવા સૂપ જેવો સુપાચ્ય ખોરાક લો.", "વાયરલ તાવ / માથાનો દુખાવો (સંભવિત)", "આરામ, પ્રવાહી અને ૩ દિવસથી વધુ રહે તો ડૉક્ટરની સલાહ"),
            "hi": ("बुखार और सिरदर्द में ये सामान्य देखभाल के कदम सहायक हो सकते हैं:\n\n1. **पर्याप्त आराम**: शरीर को स्वस्थ होने के लिए भरपूर नींद और आराम दें।\n2. **हाइड्रेशन**: उबला हुआ पानी, ORS, नारियल पानी या सूप पिएं।\n3. **ठंडी पट्टी**: तेज बुखार हो तो माथे पर सामान्य पानी की पट्टी रखें।\n4. **हल्का भोजन**: खिचड़ी या दलिया जैसा सुपाच्य आहार लें।", "संभावित वायरल बुखार / सिरदर्द", "आराम, हाइड्रेशन और 3 दिन से अधिक रहने पर डॉक्टर से मिलें"),
            "mr": ("ताप आणि डोकेदुखीत पुढील प्राथमिक काळजी उपयुक्त ठरते:\n\n1. **पुरेशी विश्रांती**: शरीर बरे होण्यासाठी चांगली झोप आणि आराम घ्या.\n2. **भरपूर द्रवपदार्थ**: उकळलेले पाणी, ORS, नारळपाणी किंवा सूप घ्या.\n3. **थंड पट्टी**: जास्त ताप असल्यास कपाळावर साध्या पाण्याची पट्टी ठेवा.\n4. **हलका आहार**: खिचडी किंवा मऊ भात यासारखा पचण्यास हलका आहार घ्या.", "संभाव्य व्हायरल ताप / डोकेदुखी", "विश्रांती, पाणी आणि 3 दिवसांपेक्षा जास्त राहिल्यास डॉक्टरांचा सल्ला"),
            "ta": ("காய்ச்சல் மற்றும் தலைவலிக்கு பின்வரும் முதற்கட்ட பராமரிப்பு உதவும்:\n\n1. **போதுமான ஓய்வு**: உடல் குணமடைய நன்கு தூங்கி ஓய்வெடுக்கவும்.\n2. **நீர்ச்சத்து**: காய்ச்சி ஆறவைத்த நீர், ORS, இளநீர் அல்லது சூப் குடிக்கவும்.\n3. **குளிர்ந்த துணி**: அதிக காய்ச்சல் இருந்தால் நெற்றியில் ஈரத்துணி வைக்கவும்.\n4. **எளிதான உணவு**: கஞ்சி அல்லது இலகுவான சத்தான உணவுகளை உட்கொள்ளவும்.", "சாத்தியமான வைரஸ் காய்ச்சல் / தலைவலி", "ஓய்வு, நீர்ச்சத்து மற்றும் 3 நாட்களுக்கு மேல் இருந்தால் மருத்துவரை அணுகவும்"),
            "en": ("Fever and headache are commonly linked to viral infections, fatigue, or seasonal illness:\n\n1. **Adequate Rest**: Prioritize sleep and avoid strenuous activity.\n2. **Hydration**: Drink clean boiled water, ORS, coconut water, or warm soups.\n3. **Cool Compress**: Apply a cool damp cloth to the forehead if temperature rises.\n4. **Light Meals**: Eat easy-to-digest foods such as porridge, khichdi, or fresh fruits.", "Possible Viral Fever / Headache", "Rest, hydrate, and consult a doctor if fever lasts over 3 days or exceeds 102°F"),
        }
        body, diag, act = responses.get(lang, responses["en"])
    # 2. Cough / Cold / Throat
    elif any(k in text for k in [
        "cough", "cold", "throat", "sneeze",
        "खांसी", "जुकाम", "गला", "सर्दी", "ખાંસી", "શરદી", "ગળું", "खोकला", "सर्दी", "இருமல்", "சளி", "தொண்டை"
    ]):
        responses = {
            "gu": ("શરદી, ખાંસી અને ગળાના દુખાવા માટે ઘરેલું કાળજી:\n\n1. **ગરમ મીઠાના પાણીના કોગળા**: દિવસમાં ૨-૩ વાર કરો.\n2. **વરાળ (Steam)**: ગરમ પાણીની વરાળથી બંધ નાકમાં રાહત મળે છે.\n3. **ગરમ પ્રવાહી**: આદુ-તુલસીનો ઉકાળો અથવા ગરમ સૂપ પીવો.\n4. **ટાળો**: ઠંડું પાણી અને ધૂળ-ધુમાડાથી બચો.", "સામાન્ય શરદી અને ખાંસી (સંભવિત)", "વરાળ, ગરમ કોગળા અને ૧ અઠવાડિયાથી વધુ રહે તો ડૉક્ટરની સલાહ"),
            "hi": ("सर्दी, खांसी और गले की खराश के लिए घरेलू देखभाल:\n\n1. **गुनगुने नमक पानी के गरारे**: दिन में 2-3 बार करें।\n2. **भाप लें**: बंद नाक और जमाव में राहत के लिए भाप लें।\n3. **गर्म पेय**: अदरक-तुलसी की चाय या गर्म सूप पिएं।\n4. **परहेज**: ठंडे पानी और धूल/धुएं से बचें।", "संभावित सामान्य जुकाम व खांसी", "भाप, गरारे और एक सप्ताह से अधिक होने पर डॉक्टर को दिखाएं"),
            "mr": ("सर्दी, खोकला आणि घशाच्या खवखवीसाठी प्राथमिक काळजी:\n\n1. **कोमट मीठ पाण्याने गुळण्या**: दिवसातून 2-3 वेळा करा.\n2. **वाफ घेणे**: नाक बंद असल्यास कोमट पाण्याची वाफ घ्या.\n3. **गरम पेय**: आले-तुळशीचा काढा किंवा गरम सूप घ्या.\n4. **टाळा**: थंड पाणी व धूर-धूळ टाळा.", "संभाव्य सर्दी आणि खोकला", "वाफ, गुळण्या आणि आठवड्यापेक्षा जास्त राहिल्यास डॉक्टरांचा सल्ला"),
            "ta": ("சளி, இருமல் மற்றும் தொண்டை வலிக்கு எளிய வீட்டுப் பராமரிப்பு:\n\n1. **உப்பு நீர் கொப்பளிப்பு**: வெதுவெதுப்பான உப்பு நீரால் ஒரு நாளைக்கு 2-3 முறை கொப்பளிக்கவும்.\n2. **ஆவி பிடித்தல்**: மூக்கடைப்பு நீங்க ஆவி பிடிக்கவும்.\n3. **சூடான பானங்கள்**: இஞ்சி-துளசி கஷாயம் அல்லது சூப் குடிக்கவும்.\n4. **தவிர்க்கவும்**: குளிர்ந்த நீர் மற்றும் தூசி/புகையைத் தவிர்க்கவும்.", "சாத்தியமான சளி மற்றும் இருமல்", "ஆவி பிடித்தல், ஓய்வு மற்றும் ஒரு வாரத்திற்கு மேல் இருந்தால் மருத்துவரை அணுகவும்"),
            "en": ("For common cold, mild cough, or sore throat:\n\n1. **Warm Saltwater Gargle**: Gargle 2–3 times daily to soothe throat irritation.\n2. **Steam Inhalation**: Helps ease nasal congestion.\n3. **Warm Fluids**: Sip warm ginger-tulsi tea, broth, or warm water.\n4. **Avoid Irritants**: Stay away from cold drinks, dust, and smoke.", "Possible Common Cold / Cough", "Rest, warm fluids, and consult a doctor if lasting over 7 days or breathing worsens"),
        }
        body, diag, act = responses.get(lang, responses["en"])
    # 3. Stomach / Digestion
    elif any(k in text for k in [
        "stomach", "acidity", "gas", "diarrhea", "vomit", "digestion",
        "पेट", "दस्त", "उल्टी", "પેટ", "એસિડિટી", "ઝાડા", "ઉલટી", "पोट", "अपचन", "வயிறு", "வாந்தி", "வயிற்றுப்போக்கு"
    ]):
        responses = {
            "gu": ("પાચન સંબંધી હળવી તકલીફ માટે:\n\n1. **ORS અને પ્રવાહી**: ઝાડા કે ઉલટી હોય તો ORS ઘૂંટડે ઘૂંટડે પીવો.\n2. **હળવો ખોરાક**: ખીચડી, મોળી છાશ કે કેળા લો.\n3. **ટાળો**: તીખો, તળેલો અને બહારનો ખોરાક ટાળો.\n4. **ચેતવણી**: સખત દુખાવો કે ૨૪ કલાકથી વધુ લક્ષણો રહે તો ડૉક્ટરનો સંપર્ક કરો.", "હળવી પાચન તકલીફ (સંભવિત)", "ORS, હળવો આહાર અને આરામ"),
            "hi": ("हल्की पाचन संबंधी समस्या या पेट दर्द के लिए:\n\n1. **ORS और तरल पदार्थ**: दस्त या उल्टी में थोड़ा-थोड़ा ORS घोल लेते रहें।\n2. **हल्का भोजन**: खिचड़ी, दलिया, छाछ या केला खाएं।\n3. **परहेज**: तला-भुना, अधिक मसालेदार और बाहर का भोजन न लें।\n4. **चेतावनी**: तेज दर्द हो या 24 घंटे में सुधार न हो तो डॉक्टर को दिखाएं।", "संभावित हल्की पाचन समस्या", "ORS, हल्का भोजन और आराम"),
            "mr": ("पचनाच्या सौम्य त्रासासाठी:\n\n1. **ORS आणि पाणी**: जुलाब किंवा उलट्या असल्यास ORS थोडे थोडे घ्या.\n2. **हलका आहार**: खिचडी, ताक किंवा केळी घ्या.\n3. **टाळा**: तेलकट, तिखट आणि बाहेरचे अन्न टाळा.\n4. **सूचना**: तीव्र वेदना किंवा २४ तासांत आराम न मिळाल्यास डॉक्टरांकडे जा.", "संभाव्य सौम्य पचन त्रास", "ORS, हलका आहार आणि विश्रांती"),
            "ta": ("லேசான வயிற்று வலி அல்லது செரிமானப் பிரச்சனைக்கு:\n\n1. **ORS மற்றும் நீர்**: வாந்தி அல்லது வயிற்றுப்போக்கு இருந்தால் சிறிது சிறிதாக ORS குடிக்கவும்.\n2. **எளிதான உணவு**: கஞ்சி, மோர் அல்லது வாழைப்பழம் உட்கொள்ளவும்.\n3. **தவிர்க்கவும்**: எண்ணெய், காரம் மற்றும் வெளி உணவுகளைத் தவிர்க்கவும்.\n4. **எச்சரிக்கை**: கடுமையான வலி அல்லது 24 மணி நேரத்தில் குறையவில்லையெனில் மருத்துவரை அணுகவும்.", "சாத்தியமான லேசான செரிமானப் பிரச்சனை", "ORS, எளிய உணவு மற்றும் ஓய்வு"),
            "en": ("For mild stomach discomfort, acidity, or digestive upset:\n\n1. **Hydration & ORS**: Sip oral rehydration solution (ORS) frequently if you have diarrhea or vomiting.\n2. **Bland Diet**: Eat plain rice, porridge, buttermilk, or bananas.\n3. **Avoid Triggers**: Skip spicy, fried, oily foods and excess caffeine.\n4. **Seek Care**: Visit a doctor if pain is severe, bloody stools appear, or symptoms exceed 24 hours.", "Possible Mild Digestive Discomfort", "ORS hydration, light meals, and medical review if persistent"),
        }
        body, diag, act = responses.get(lang, responses["en"])
    # 4. General Nutrition / Wellness fallback
    else:
        responses = {
            "gu": ("હેલ્થમિત્ર માર્ગદર્શન:\n\n1. **સંતુલિત આહાર**: તાજા શાકભાજી, ફળો, કઠોળ અને પૂરતું પ્રોટીન લો.\n2. **પાણી**: દરરોજ ૮-૧૦ ગ્લાસ સ્વચ્છ પાણી પીવો.\n3. **પૂરતી ઊંઘ**: ૭-૮ કલાકની શાંત ઊંઘ લો.\n4. **ચોક્કસ લક્ષણો જણાવો**: વધુ યોગ્ય માર્ગદર્શન માટે તમારા લક્ષણો અને તેનો સમયગાળો જણાવો.", "સામાન્ય સ્વાસ્થ્ય માર્ગદર્શન", "સ્વસ્થ જીવનશૈલી અને જરૂર જણાય તો ડૉક્ટરની સલાહ"),
            "hi": ("हेल्थमित्र सामान्य मार्गदर्शन:\n\n1. **संतुलित आहार**: ताजी सब्जियां, फल, दालें और अनाज लें।\n2. **पानी**: प्रतिदिन 8-10 गिलास साफ पानी पिएं।\n3. **पर्याप्त नींद**: 7-8 घंटे की अच्छी नींद लें।\n4. **विवरण साझा करें**: बेहतर मार्गदर्शन के लिए अपने लक्षण और उनकी अवधि लिखें।", "सामान्य स्वास्थ्य मार्गदर्शन", "स्वस्थ दिनचर्या एवं आवश्यकता पड़ने पर चिकित्सकीय सलाह"),
            "mr": ("हेल्थमित्र सामान्य मार्गदर्शन:\n\n1. **संतुलित आहार**: ताज्या भाज्या, फळे, डाळी आणि धान्य घ्या.\n2. **पाणी**: दररोज 8-10 ग्लास स्वच्छ पाणी प्या.\n3. **पुरेशी झोप**: 7-8 तासांची शांत झोप घ्या.\n4. **तपशील सांगा**: अचूक मार्गदर्शनासाठी तुमची लक्षणे आणि कालावधी लिहा.", "सामान्य आरोग्य मार्गदर्शन", "निरोगी जीवनशैली व गरजेनुसार डॉक्टरांचा सल्ला"),
            "ta": ("ஹெல்த்மித்ரா பொது வழிகாட்டுதல்:\n\n1. **சமச்சீர் உணவு**: புதிய காய்கறிகள், பழங்கள், பருப்பு மற்றும் தானியங்களை உட்கொள்ளவும்.\n2. **நீர்**: தினமும் 8-10 டம்ளர் சுத்தமான நீர் குடிக்கவும்.\n3. **நல்ல தூக்கம்**: 7-8 மணி நேரம் ஓய்வெடுக்கவும்.\n4. **விவரங்களைப் பகிரவும்**: மேலும் துல்லியமான வழிகாட்டுதலுக்கு உங்கள் அறிகுறிகள் மற்றும் கால அளவைக் குறிப்பிடவும்.", "பொது சுகாதார வழிகாட்டுதல்", "ஆரோக்கியமான வாழ்க்கை முறை மற்றும் தேவையானால் மருத்துவ ஆலோசனை"),
            "en": ("HealthMitra General Wellness Guidance:\n\n1. **Balanced Diet**: Include leafy vegetables, seasonal fruits, lentils, and whole grains.\n2. **Hydration**: Drink 8–10 glasses of clean water daily.\n3. **Rest**: Aim for 7–8 hours of sleep every night.\n4. **Share More Detail**: Describe specific symptoms and how long you have had them for more tailored guidance.", "General Health Guidance", "Maintain healthy habits and consult a qualified doctor for medical concerns"),
        }
        body, diag, act = responses.get(lang, responses["en"])

    disclaimer = DISCLAIMER_BY_LANG.get(lang, DISCLAIMER_BY_LANG["en"])
    return {
        "response": f"{body}\n\n{disclaimer}",
        "confidence": 0.78,
        "should_escalate": False,
        "ai_diagnosis": diag,
        "recommended_action": act,
        "provider": "deterministic_fallback",
        "model_used": None,
        "fallback_used": True,
        "disclaimer": disclaimer,
    }
