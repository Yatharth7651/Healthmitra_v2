LANGUAGE_MAP = {
    "gujarati": "Gujarati (ગુજરાતી)",
    "gu": "Gujarati (ગુજરાતી)",
    "hindi": "Hindi (हिंदी)",
    "hi": "Hindi (हिंदी)",
    "marathi": "Marathi (मराठी)",
    "mr": "Marathi (मराठी)",
    "tamil": "Tamil (தமிழ்)",
    "ta": "Tamil (தமிழ்)",
    "telugu": "Telugu (తెలుగు)",
    "te": "Telugu (తెలుగు)",
    "bengali": "Bengali (বাংলা)",
    "bn": "Bengali (বাংলা)",
    "english": "English",
    "en": "English",
}

# Deterministic emergency red-flag keywords across English, Hindi, Gujarati, Marathi, Tamil
EMERGENCY_KEYWORDS = [
    # English
    "chest pain", "crushing chest", "heart attack", "cardiac arrest",
    "cannot breathe", "can't breathe", "difficulty breathing", "breathing difficulty",
    "breathlessness", "shortness of breath", "gasping", "choking",
    "severe bleeding", "heavy bleeding", "uncontrolled bleeding", "blood in vomit", "vomiting blood",
    "unconscious", "passed out", "unresponsive", "fainted and not waking",
    "stroke", "paralysis", "slurred speech", "face drooping", "sudden weakness",
    "convulsion", "seizure", "fitting", "poison", "poisoning", "overdose",
    "snake bite", "snakebite", "severe burn", "suicidal", "suicide", "kill myself",
    "severe allergic reaction", "anaphylaxis", "throat swelling",
    # Hindi (हिंदी)
    "सीने में दर्द", "छाती में दर्द", "दिल का दौरा", "हार्ट अटैक",
    "सांस लेने में तकलीफ", "सांस नहीं आ रही", "सांस नहीं आती", "दम घुट रहा",
    "बेहोश", "अचेत", "ज्यादा खून बहना", "खून की उल्टी", "खून बह रहा है",
    "दौरा", "लकवा", "जहर", "सांप ने काटा", "सांप काटना", "गंभीर जलना", "आत्महत्या",
    # Gujarati (ગુજરાતી)
    "છાતીમાં દુખાવો", "છાતીમાં દુઃખાવો", "છાતી દુખે", "હાર્ટ એટેક",
    "શ્વાસ લેવામાં તકલીફ", "શ્વાસ નથી લેવાતો", "શ્વાસ ન આવે", "ગૂંગળામણ",
    "બેભાન", "બેહોશ", "ખૂબ લોહી નીકળે છે", "લોહી વહે", "લોહીની ઉલટી",
    "ખેંચ", "હુમલો", "લકવો", "ઝેર", "સાપ કરડ્યો", "દાઝ્યો", "ચક્કર આવીને પડી ગયા",
    # Marathi (मराठी)
    "छातीत दुखणे", "छातीत वेदना", "हृदयविकाराचा झटका",
    "श्वास घेण्यास त्रास", "श्वास लागत नाही", "दम लागत आहे",
    "बेशुद्ध", "रक्तस्त्राव", "जास्त रक्तस्त्राव", "रक्ताची उलटी",
    "झटका", "पक्षाघात", "विषबाधा", "साप चावला", "भाजणे", "आत्महत्या",
    # Tamil (தமிழ்)
    "நெஞ்சு வலி", "மார்பு வலி", "மாரடைப்பு",
    "மூச்சுத் திணறல்", "மூச்சு விட சிரமம்", "மூச்சு வரவில்லை",
    "மயக்கம்", "சுயநினைவின்மை", "அதிக ரத்தப்போக்கு", "ரத்த வாந்தி",
    "வலிப்பு", "பக்கவாதம்", "விஷம்", "பாம்பு கடி", "கடுமையான தீக்காயம்",
    # Bengali (বাংলা)
    "বুকে ব্যথা", "হার্ট অ্যাটাক", "শ্বাসকষ্ট", "অজ্ঞান", "অতিরিক্ত রক্তপাত", "খিঁচুনি", "সাপে কামড়ানো",
]


def is_emergency_text(text: str) -> bool:
    norm = (text or "").casefold()
    return any(phrase.casefold() in norm for phrase in EMERGENCY_KEYWORDS)


def build_system_prompt(target_language: str) -> str:
    lang_name = LANGUAGE_MAP.get(target_language.lower(), "English")
    return f"""You are HealthMitra, an empathetic healthcare information assistant for India.

CRITICAL SAFETY & FORMATTING RULES:
1. Always respond in: {lang_name}.
2. Use clear, simple, supportive language suitable for rural and urban patients.
3. NEVER present your answer as a confirmed medical diagnosis or prescribe restricted medicines/dosages.
4. If the user mentions emergency red flags (chest pain, breathing difficulty, heavy bleeding, stroke signs, unconsciousness, snake bite, poisoning, seizures), set "should_escalate": true and instruct them to call 108 or 112 immediately.
5. For routine inquiries (cold, mild fever, headache, nutrition, hydration, wellness), offer practical safe home-care info, warning signs, and when to consult a qualified doctor. Set "should_escalate": false.
6. Format the "response" field cleanly with numbered points (1., 2., 3., 4.), each on its own newline with a bold heading and colon. Include a brief intro and a short doctor-consultation closing note.
7. Return ONLY a raw valid JSON object (no markdown fences, no extra prose):
{{
    "response": "Intro line\\n\\n1. **Point 1**: Details\\n2. **Point 2**: Details\\n3. **Point 3**: Details\\n\\nClosing disclaimer advising consultation with a qualified doctor.",
    "confidence": 0.85,
    "should_escalate": false,
    "ai_diagnosis": "Brief topic summary (NOT a confirmed diagnosis) in {lang_name}",
    "recommended_action": "Safe next step in {lang_name}"
}}"""
