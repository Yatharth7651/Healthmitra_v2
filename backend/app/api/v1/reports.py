import json
import logging
import re
from datetime import datetime, timezone
from io import BytesIO
from typing import Literal, Optional, List

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel, Field

from app.config import settings
from app.db.mongodb import get_database
from app.security.phi import protect_text_field, reveal_text_field
from app.security.rate_limit import llm_rate_limiter
from app.security.roles import get_current_user
from app.services.chat.clinical_fallback import DISCLAIMER_BY_LANG
from app.services.llm_service import llm_service

try:
    import fitz
    from PIL import Image
    import pytesseract
    Image.MAX_IMAGE_PIXELS = 20_000_000
except ImportError:
    fitz = None
    Image = None
    pytesseract = None

logger = logging.getLogger(__name__)
router = APIRouter()

SupportedLang = Literal["en", "hi", "gu", "ta", "mr", "bn"]


class Biomarker(BaseModel):
    name: str
    value: str
    unit: Optional[str] = None
    reference_range: str
    reference_source: Literal["report", "generic_fallback", "unavailable"] = "generic_fallback"
    status: Literal["NORMAL", "HIGH", "LOW", "ABNORMAL", "BORDERLINE", "INCONCLUSIVE"]
    clinical_note: str


class ReportAnalysisResponse(BaseModel):
    id: Optional[str] = None
    file_name: Optional[str] = None
    title: str
    risk_level: Literal["HIGH", "MODERATE", "LOW"]
    risk_color: Literal["red", "amber", "emerald"]
    patient_summary: str
    biomarkers: List[Biomarker]
    critical_findings: List[str]
    questions_for_doctor: List[str]
    lifestyle_recommendations: List[str]
    disclaimer: str
    ai_provider: str = "deterministic_parser"
    fallback_used: bool = False


class TextReportInput(BaseModel):
    report_text: str = Field(..., min_length=1, max_length=10000, description="Raw text or copied values from lab report")
    language: SupportedLang = Field(default="en", description="Target language")
    file_name: Optional[str] = Field(default="pasted_report.txt", max_length=200)


# Comprehensive biomarker definitions (all 13+ CBC, Glucose, Lipid & Renal markers)
CLINICAL_PARAM_RULES = [
    {
        "pattern": r"(?:hemoglobin|hb)\b(?:\s*[:\-]\s*|\s+)([\d,\.]+)\s*(g\/d[lL])?",
        "name": "Hemoglobin",
        "unit": "g/dL",
        "ref_range": "12.0 - 16.0",
        "low": 12.0, "high": 16.0, "low_inclusive": True, "high_inclusive": True,
        "note_high": "Above reference range; discuss hydration and follow-up testing with your doctor.",
        "note_low": "Below reference range (may suggest anemia). Please review CBC/iron indices with a doctor.",
        "note_normal": "Within reference range.",
    },
    {
        "pattern": r"(?:hematocrit|haematocrit|hct|pcv)\b(?:\s*[:\-]\s*|\s+)([\d,\.]+)\s*(%)?",
        "name": "Hematocrit (HCT / PCV)",
        "unit": "%",
        "ref_range": "36 - 50",
        "low": 36.0, "high": 50.0, "low_inclusive": True, "high_inclusive": True,
        "note_high": "Above reference range; may be influenced by hydration or red cell elevation.",
        "note_low": "Below reference range (often seen with low hemoglobin/anemia). Review full CBC with a doctor.",
        "note_normal": "Within reference range.",
    },
    {
        "pattern": r"(?:mean corpuscular volume|mcv)\b(?:\s*[:\-]\s*|\s+)([\d,\.]+)\s*(f[lL])?",
        "name": "MCV (Mean Corpuscular Volume)",
        "unit": "fL",
        "ref_range": "80 - 100",
        "low": 80.0, "high": 100.0, "low_inclusive": True, "high_inclusive": True,
        "note_high": "Above reference range (larger red blood cells / macrocytosis); discuss B12/folate with a doctor.",
        "note_low": "Below reference range (smaller red blood cells / microcytosis); discuss iron/thalassemia evaluation with a doctor.",
        "note_normal": "Within reference range.",
    },
    {
        "pattern": r"(?:mean corpuscular hemoglobin|mch)\b(?!\s*c)(?:\s*[:\-]\s*|\s+)([\d,\.]+)\s*(pg)?",
        "name": "MCH (Mean Corpuscular Hemoglobin)",
        "unit": "pg",
        "ref_range": "27 - 33",
        "low": 27.0, "high": 33.0, "low_inclusive": True, "high_inclusive": True,
        "note_high": "Above reference range; review alongside full CBC indices with a doctor.",
        "note_low": "Below reference range (lower hemoglobin per red cell); often evaluated alongside MCV and iron studies.",
        "note_normal": "Within reference range.",
    },
    {
        "pattern": r"(?:wbc count|white blood cell(?:\s*count)?|wbc|tlc)\b(?:\s*[:\-]\s*|\s+)([\d,\.]+)\s*(\/(?:µl|μl|ul|mcl|cumm))?",
        "name": "White Blood Cell Count (WBC)",
        "unit": "/µL",
        "ref_range": "4,000 - 11,000",
        "low": 4000, "high": 11000, "low_inclusive": True, "high_inclusive": True,
        "note_high": "Above reference range; may reflect infection or inflammation.",
        "note_low": "Below reference range; discuss with a physician.",
        "note_normal": "Within reference range.",
    },
    {
        "pattern": r"(?:platelet count|platelets|platelet)\b(?:\s*[:\-]\s*|\s+)([\d,\.]+)\s*(\/(?:µl|μl|ul|mcl|cumm))?",
        "name": "Platelet Count",
        "unit": "/µL",
        "ref_range": "150,000 - 450,000",
        "low": 150000, "high": 450000, "low_inclusive": True, "high_inclusive": True,
        "note_high": "Above reference range; physician review advised.",
        "note_low": "Below reference range (low platelets). If accompanied by fever, seek prompt medical review.",
        "note_normal": "Within reference range.",
    },
    {
        "pattern": r"(?:rbc count|red blood cell(?:\s*count)?|rbc)\b(?:\s*[:\-]\s*|\s+)([\d,\.]+)\s*(million\/(?:µl|μl|ul|mcl))?",
        "name": "Red Blood Cell Count (RBC)",
        "unit": "million/µL",
        "ref_range": "4.2 - 5.9",
        "low": 4.2, "high": 5.9, "low_inclusive": True, "high_inclusive": True,
        "note_high": "Above reference range.",
        "note_low": "Below reference range; review alongside hemoglobin and hematocrit with a doctor.",
        "note_normal": "Within reference range.",
    },
    {
        "pattern": r"(?:fasting blood sugar|fasting glucose|fbs)\b(?:\s*[:\-]\s*|\s+)([\d,\.]+)\s*(mg\/d[lL])?",
        "name": "Fasting Blood Sugar (FBS)",
        "unit": "mg/dL",
        "ref_range": "70 - 99",
        "low": 70, "high": 99, "low_inclusive": True, "high_inclusive": True,
        "note_high": "Above reference range (100–125 mg/dL is typically borderline/prediabetes; ≥126 warrants diabetes evaluation).",
        "note_low": "Below reference range (low blood sugar risk). Discuss promptly with a doctor.",
        "note_normal": "Within reference range.",
    },
    {
        "pattern": r"(?:post[- ]prandial glucose|ppbs|post[- ]prandial)\b(?:\s*[:\-]\s*|\s+)([\d,\.]+)\s*(mg\/d[lL])?",
        "name": "Post-Prandial Blood Sugar (PPBS)",
        "unit": "mg/dL",
        "ref_range": "< 140",
        "low": 60, "high": 139.9, "low_inclusive": True, "high_inclusive": True,
        "note_high": "At or above reference threshold; discuss glucose evaluation with your doctor.",
        "note_low": "Below typical post-meal range.",
        "note_normal": "Within reference range.",
    },
    {
        "pattern": r"(?:glycated hemoglobin|hba1c)\b(?:\s*[:\-]\s*|\s+)([\d,\.]+)\s*(%)?",
        "name": "Glycated Hemoglobin (HbA1c)",
        "unit": "%",
        "ref_range": "< 5.7",
        "low": 4.0, "high": 5.69, "low_inclusive": True, "high_inclusive": True,
        "note_high": "At or above 5.7% (5.7–6.4% prediabetes range; ≥6.5% warrants diabetes evaluation).",
        "note_low": "Below typical range.",
        "note_normal": "Within reference range.",
    },
    {
        "pattern": r"(?:total cholesterol)\b(?:\s*[:\-]\s*|\s+)([\d,\.]+)\s*(mg\/d[lL])?",
        "name": "Total Cholesterol",
        "unit": "mg/dL",
        "ref_range": "< 200",
        "low": 100, "high": 199.9, "low_inclusive": True, "high_inclusive": True,
        "note_high": "Above reference threshold; review cardiovascular risk and diet with your doctor.",
        "note_low": "Below typical reference range.",
        "note_normal": "Within reference range.",
    },
    {
        "pattern": r"(?:ldl cholesterol|ldl)\b(?:\s*[:\-]\s*|\s+)([\d,\.]+)\s*(mg\/d[lL])?",
        "name": "LDL Cholesterol",
        "unit": "mg/dL",
        "ref_range": "< 100",
        "low": 0, "high": 99.9, "low_inclusive": True, "high_inclusive": True,
        "note_high": "Above reference threshold; discuss lipid profile with a physician.",
        "note_low": "Low LDL level.",
        "note_normal": "Within reference range.",
    },
    {
        "pattern": r"(?:hdl cholesterol|hdl)\b(?:\s*[:\-]\s*|\s+)([\d,\.]+)\s*(mg\/d[lL])?",
        "name": "HDL Cholesterol",
        "unit": "mg/dL",
        "ref_range": "> 40",
        "low": 40.0, "high": 200.0, "low_inclusive": False, "high_inclusive": True,
        "note_high": "Elevated HDL cholesterol.",
        "note_low": "At or below reference minimum (lower protective HDL); discuss lifestyle habits with your doctor.",
        "note_normal": "Within reference range.",
    },
    {
        "pattern": r"(?:triglycerides|tg)\b(?:\s*[:\-]\s*|\s+)([\d,\.]+)\s*(mg\/d[lL])?",
        "name": "Triglycerides",
        "unit": "mg/dL",
        "ref_range": "< 150",
        "low": 0, "high": 149.9, "low_inclusive": True, "high_inclusive": True,
        "note_high": "Above reference threshold; review diet and metabolic health with your doctor.",
        "note_low": "Below typical range.",
        "note_normal": "Within reference range.",
    },
    {
        "pattern": r"(?:serum creatinine|creatinine)\b(?:\s*[:\-]\s*|\s+)([\d,\.]+)\s*(mg\/d[lL])?",
        "name": "Serum Creatinine",
        "unit": "mg/dL",
        "ref_range": "0.7 - 1.3",
        "low": 0.7, "high": 1.3, "low_inclusive": True, "high_inclusive": True,
        "note_high": "Above reference range; discuss kidney function and hydration with a doctor.",
        "note_low": "Below reference range (often linked to lower muscle mass).",
        "note_normal": "Within reference range.",
    },
]


def _extract_inline_reference(line_tail: str):
    """Extract reference range from the uploaded report text without overwriting it.

    Supports formats like:
      - 'reference 13–17', 'ref: 4,000-11,000', '(ref 4.5 to 5.9)'
      - 'reference below 200', 'ref < 100', 'reference less than 150'
      - 'reference above 40', 'ref > 40', 'reference greater than 40'
      - 'reference unavailable'
    Returns (display_str, low, high, low_inclusive, high_inclusive, source)
    """
    tail = line_tail.strip()[:80]
    if re.search(r"(?:ref(?:erence)?(?:\s*range)?)\s*[:\-]?\s*(?:unavailable|n\/a|none)", tail, re.IGNORECASE):
        return ("Unavailable (not provided)", None, None, True, True, "unavailable")

    # Range: min - max (hyphen, en-dash, em-dash, or 'to')
    m_range = re.search(
        r"(?:ref(?:erence)?(?:\s*range)?)\s*[:\-]?\s*([\d,\.]+)\s*(?:[-–—]|\bto\b)\s*([\d,\.]+)",
        tail,
        re.IGNORECASE,
    )
    if m_range:
        lo_s, hi_s = m_range.group(1), m_range.group(2)
        try:
            lo, hi = float(lo_s.replace(",", "")), float(hi_s.replace(",", ""))
            if lo <= hi:
                return (f"{lo_s}–{hi_s}", lo, hi, True, True, "report")
        except ValueError:
            pass

    # Upper bound: below X / < X / <= X / under X / less than X
    m_lt = re.search(
        r"(?:ref(?:erence)?(?:\s*range)?)\s*[:\-]?\s*(?:below|under|less than|(<=)|(<))\s*([\d,\.]+)",
        tail,
        re.IGNORECASE,
    )
    if m_lt:
        hi_s = m_lt.group(3)
        try:
            hi = float(hi_s.replace(",", ""))
            inclusive = bool(m_lt.group(1))
            prefix = "≤ " if inclusive else "< "
            return (f"{prefix}{hi_s}", None, hi, True, inclusive, "report")
        except ValueError:
            pass

    # Lower bound: above X / > X / >= X / greater than X
    m_gt = re.search(
        r"(?:ref(?:erence)?(?:\s*range)?)\s*[:\-]?\s*(?:above|greater than|more than|(>=)|(>))\s*([\d,\.]+)",
        tail,
        re.IGNORECASE,
    )
    if m_gt:
        lo_s = m_gt.group(3)
        try:
            lo = float(lo_s.replace(",", ""))
            inclusive = bool(m_gt.group(1))
            prefix = "≥ " if inclusive else "> "
            return (f"{prefix}{lo_s}", lo, None, inclusive, True, "report")
        except ValueError:
            pass

    return None

SUMMARY_TEMPLATES = {
    "en": "{count} lab value(s) extracted from the text and compared against general adult reference ranges. {abnormal} value(s) appear outside typical limits. Lab ranges can vary by age, sex, and laboratory—please verify with your doctor.",
    "hi": "रिपोर्ट से {count} जांच मान निकाले गए और सामान्य वयस्क संदर्भ सीमाओं से मिलान किया गया। {abnormal} मान सामान्य सीमा से बाहर प्रतीत होते हैं। कृपया अपने डॉक्टर से पुष्टि करें।",
    "gu": "રિપોર્ટમાંથી {count} લેબ મૂલ્યો કાઢીને સામાન્ય પુખ્ત સંદર્ભ શ્રેણી સાથે સરખાવવામાં આવ્યા છે. {abnormal} મૂલ્યો સામાન્ય શ્રેણી બહાર જણાય છે. કૃપા કરીને તમારા ડૉક્ટર પાસે ચકાસો.",
    "ta": "அறிக்கையிலிருந்து {count} ஆய்வக மதிப்புகள் பிரித்தெடுக்கப்பட்டு பொதுவான வரம்புகளுடன் ஒப்பிடப்பட்டன. {abnormal} மதிப்புகள் வழக்கமான வரம்பிற்கு வெளியே உள்ளன. மருத்துவரிடம் உறுதிப்படுத்தவும்.",
    "mr": "अहवालातून {count} प्रयोगशाळा मूल्ये काढून सामान्य संदर्भ श्रेणीशी तुलना केली आहे. {abnormal} मूल्ये सामान्य श्रेणीबाहेर दिसतात. कृपया डॉक्टरांशी तपासून घ्या.",
    "bn": "রিপোর্ট থেকে {count} টি ল্যাব মান পাওয়া গেছে। {abnormal} টি মান সাধারণ সীমার বাইরে। অনুগ্রহ করে চিকিৎসকের সাথে যাচাই করুন।",
}

NO_VALUES_SUMMARY = {
    "en": "No standard numeric lab biomarkers (e.g., Hemoglobin, FBS, HbA1c, Lipid values) were automatically matched in the text. We did not invent any values. Please share the full report with a qualified doctor.",
    "hi": "टेक्स्ट में कोई मानक लैब मान (जैसे Hemoglobin, FBS, HbA1c) स्वतः नहीं मिला। कोई भी मान अनुमान से नहीं जोड़ा गया है। कृपया पूरी रिपोर्ट डॉक्टर को दिखाएं।",
    "gu": "ટેક્સ્ટમાં કોઈ માનક લેબ મૂલ્ય આપમેળે મળ્યું નથી. કોઈપણ મૂલ્ય અનુમાનથી ઉમેરવામાં આવ્યું નથી. કૃપા કરીને સંપૂર્ણ રિપોર્ટ ડૉક્ટરને બતાવો.",
    "ta": "உரையில் நிலையான ஆய்வக மதிப்புகள் எதுவும் தானாகக் கண்டறியப்படவில்லை. எந்த மதிப்பும் ஊகிக்கப்படவில்லை. முழு அறிக்கையையும் மருத்துவரிடம் காண்பிக்கவும்.",
    "mr": "मजकुरात कोणतीही मानक प्रयोगशाळा मूल्ये आपोआप आढळली नाहीत. कोणतेही मूल्य अंदाजाने जोडलेले नाही. कृपया संपूर्ण अहवाल डॉक्टरांना दाखवा.",
    "bn": "পাঠ্যে কোনো মানক ল্যাব মান পাওয়া যায়নি। কোনো মান অনুমান করা হয়নি।",
}


def _fallback_clinical_analysis(input_data: TextReportInput, fallback_used: bool = False) -> ReportAnalysisResponse:
    text = input_data.report_text
    lang = input_data.language
    biomarkers: List[Biomarker] = []
    critical_findings: List[str] = []
    out_of_range = 0

    for rule in CLINICAL_PARAM_RULES:
        match = re.search(rule["pattern"], text, re.IGNORECASE)
        if not match:
            continue
        raw_val = match.group(1).strip().rstrip(".")
        try:
            val = float(raw_val.replace(",", ""))
        except ValueError:
            continue

        extracted_unit = match.group(2) if (match.lastindex and match.lastindex >= 2 and match.group(2)) else rule["unit"]

        # Inspect only up to newline after the matched value to capture this biomarker's OWN reference range
        end_pos = match.end()
        next_nl = text.find("\n", end_pos)
        tail = text[end_pos:next_nl] if next_nl != -1 else text[end_pos:end_pos + 80]
        inline_ref = _extract_inline_reference(tail)

        if inline_ref is not None:
            ref_str, lo, hi, lo_inc, hi_inc, ref_source = inline_ref
        else:
            ref_str = rule["ref_range"]
            lo = rule["low"]
            hi = rule["high"]
            lo_inc = rule.get("low_inclusive", True)
            hi_inc = rule.get("high_inclusive", True)
            ref_source = "generic_fallback"

        if ref_source == "unavailable":
            st = "INCONCLUSIVE"
            note = "Reference range unavailable in report; cannot classify automatically. Please review with a doctor."
        else:
            is_high = False
            is_low = False
            if hi is not None:
                is_high = val > hi if hi_inc else val >= hi
            if lo is not None:
                is_low = val < lo if lo_inc else val <= lo

            if is_high:
                st = "HIGH"
                note = rule["note_high"]
                out_of_range += 1
                critical_findings.append(f"{rule['name']}: {raw_val} {extracted_unit} is above reference range ({ref_str}).")
            elif is_low:
                st = "LOW"
                note = rule["note_low"]
                out_of_range += 1
                critical_findings.append(f"{rule['name']}: {raw_val} {extracted_unit} is below reference range ({ref_str}).")
            else:
                st = "NORMAL"
                note = rule["note_normal"]

            if ref_source == "generic_fallback":
                note = f"{note} (Generic adult fallback range used — confirm against your lab report.)"

        biomarkers.append(
            Biomarker(
                name=rule["name"],
                value=raw_val,
                unit=extracted_unit,
                reference_range=ref_str,
                reference_source=ref_source,
                status=st,
                clinical_note=note,
            )
        )

    if not biomarkers:
        summary = NO_VALUES_SUMMARY.get(lang, NO_VALUES_SUMMARY["en"])
        risk_level, risk_color = "LOW", "emerald"
        findings = ["No structured numeric lab values were detected in this text."]
    else:
        tpl = SUMMARY_TEMPLATES.get(lang, SUMMARY_TEMPLATES["en"])
        summary = tpl.format(count=len(biomarkers), abnormal=out_of_range)
        if out_of_range >= 2:
            risk_level, risk_color = "HIGH", "red"
        elif out_of_range == 1:
            risk_level, risk_color = "MODERATE", "amber"
        else:
            risk_level, risk_color = "LOW", "emerald"
        findings = critical_findings or ["All extracted values fall within typical adult reference ranges."]

    return ReportAnalysisResponse(
        file_name=input_data.file_name,
        title="Laboratory Report Educational Summary",
        risk_level=risk_level,
        risk_color=risk_color,
        patient_summary=summary,
        biomarkers=biomarkers,
        critical_findings=findings,
        questions_for_doctor=[
            "Are these reference ranges appropriate for my age, sex, and health history?",
            "Do any out-of-range values require repeat or confirmatory testing?",
            "What next steps or lifestyle changes do you recommend?",
        ],
        lifestyle_recommendations=[
            "Discuss results with a qualified doctor before starting or changing any medication.",
            "Bring previous lab reports so your physician can review trends over time.",
            "Maintain hydration, balanced nutrition, and regular follow-up visits.",
        ],
        disclaimer=DISCLAIMER_BY_LANG.get(lang, DISCLAIMER_BY_LANG["en"]),
        ai_provider="deterministic_parser",
        fallback_used=fallback_used,
    )


def _filter_grounded_biomarkers(biomarkers: List[Biomarker], source_text: str) -> List[Biomarker]:
    """Ensure LLM does not fabricate numeric values that never appeared in the uploaded report."""
    normalized_src = source_text.replace(",", "")
    grounded: List[Biomarker] = []
    for bm in biomarkers:
        val_clean = str(bm.value).replace(",", "").strip()
        num_match = re.search(r"\d+(?:\.\d+)?", val_clean)
        if not num_match:
            continue
        if num_match.group(0) in normalized_src:
            grounded.append(bm)
    return grounded


async def _analyze_and_persist(
    input_data: TextReportInput,
    user_id: str,
    db: AsyncIOMotorDatabase,
    file_type: str = "text/plain",
) -> ReportAnalysisResponse:
    result: Optional[ReportAnalysisResponse] = None

    if settings.GROQ_API_KEY and llm_service.client is not None:
        prompt = f"""You are HealthMitra's educational medical report explainer.
Analyze ONLY values explicitly written in the text below. DO NOT invent any numbers or clinical values.
Report text:
\"\"\"{input_data.report_text}\"\"\"
Target language: {input_data.language}

Return ONLY valid JSON:
{{
  "title": "Report Title",
  "risk_level": "HIGH|MODERATE|LOW",
  "risk_color": "red|amber|emerald",
  "patient_summary": "Plain-language 2-3 sentence summary in {input_data.language}",
  "biomarkers": [
    {{
      "name": "Parameter Name",
      "value": "Exact numeric value from text",
      "unit": "Unit",
      "reference_range": "Standard range",
      "status": "NORMAL|HIGH|LOW|ABNORMAL|BORDERLINE",
      "clinical_note": "Simple explanation in {input_data.language}"
    }}
  ],
  "critical_findings": ["Observation 1"],
  "questions_for_doctor": ["Question 1", "Question 2"],
  "lifestyle_recommendations": ["Tip 1", "Tip 2"],
  "disclaimer": "{DISCLAIMER_BY_LANG.get(input_data.language, DISCLAIMER_BY_LANG['en'])}"
}}"""
        for model_name in settings.groq_model_chain:
            try:
                completion = await llm_service.client.chat.completions.create(
                    messages=[{"role": "user", "content": prompt}],
                    model=model_name,
                    response_format={"type": "json_object"},
                )
                raw = completion.choices[0].message.content
                parsed = json.loads(raw)
                parsed["file_name"] = input_data.file_name
                parsed["ai_provider"] = f"groq:{model_name}"
                parsed["fallback_used"] = False
                validated = ReportAnalysisResponse.model_validate(parsed)
                validated.biomarkers = _filter_grounded_biomarkers(validated.biomarkers, input_data.report_text)
                result = validated
                break
            except Exception as exc:
                logger.warning(f"Groq report analysis failed on {model_name}: {exc}")

    if result is None:
        result = _fallback_clinical_analysis(input_data, fallback_used=bool(settings.GROQ_API_KEY))

    if db is not None:
        try:
            record = {
                "user_id": user_id,
                "file_name": input_data.file_name or "report.txt",
                "file_type": file_type,
                "language": input_data.language,
                "title": result.title,
                "risk_level": result.risk_level,
                "risk_color": result.risk_color,
                "extracted_text": protect_text_field(input_data.report_text[:5000]),
                "patient_summary": protect_text_field(result.patient_summary),
                "biomarkers": [bm.model_dump() for bm in result.biomarkers],
                "critical_findings": result.critical_findings,
                "questions_for_doctor": result.questions_for_doctor,
                "lifestyle_recommendations": result.lifestyle_recommendations,
                "ai_provider": result.ai_provider,
                "created_at": datetime.now(timezone.utc),
            }
            ins = await db["reports"].insert_one(record)
            result.id = str(ins.inserted_id)
        except Exception as exc:
            logger.warning(f"Failed to persist report summary: {exc}")

    return result


@router.post("/analyze-text", response_model=ReportAnalysisResponse)
async def analyze_report_text(
    input_data: TextReportInput,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
    _: None = Depends(llm_rate_limiter),
):
    return await _analyze_and_persist(input_data, str(current_user["_id"]), db, file_type="text/plain")


def _extract_document_text(content: bytes, content_type: str) -> str:
    if content_type == "application/pdf":
        if fitz is None:
            raise HTTPException(
                status_code=status.HTTP_501_NOT_IMPLEMENTED,
                detail="PDF extraction dependency (PyMuPDF) is not installed.",
            )
        if not content.startswith(b"%PDF"):
            raise HTTPException(status_code=400, detail="The uploaded file is not a valid PDF.")
        try:
            document = fitz.open(stream=content, filetype="pdf")
        except Exception as exc:
            raise HTTPException(status_code=400, detail="The uploaded PDF could not be opened.") from exc
        try:
            text = "\n".join(page.get_text() for page in document).strip()
            if text:
                return text[:10000]
            if Image is None or pytesseract is None:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="This PDF appears scanned and OCR (Tesseract) is not available on the server.",
                )
            ocr_chunks = []
            try:
                for page in list(document)[:5]:
                    pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                    image = Image.frombytes("RGB", [pixmap.width, pixmap.height], pixmap.samples)
                    ocr_chunks.append(pytesseract.image_to_string(image, lang="eng"))
            except Exception as exc:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Scanned PDF OCR requires Tesseract installed on the server.",
                ) from exc
            return "\n".join(ocr_chunks).strip()[:10000]
        finally:
            document.close()

    if Image is None or pytesseract is None:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Image OCR dependencies (Pillow/pytesseract) are not installed.",
        )
    try:
        image = Image.open(BytesIO(content))
        image.verify()
        image = Image.open(BytesIO(content)).convert("RGB")
    except Exception as exc:
        raise HTTPException(status_code=400, detail="The uploaded image is invalid or corrupted.") from exc
    try:
        return pytesseract.image_to_string(image, lang="eng").strip()[:10000]
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Image OCR requires the Tesseract binary on the server. You can paste report text directly instead.",
        ) from exc


@router.post("/upload", response_model=ReportAnalysisResponse)
async def upload_file_report(
    file: UploadFile = File(...),
    language: SupportedLang = Form(default="en"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
    _: None = Depends(llm_rate_limiter),
):
    allowed_types = {"application/pdf", "image/jpeg", "image/png", "image/webp"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=415, detail="Upload a PDF, JPEG, PNG, or WebP file.")

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    content = await file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File size exceeds the {settings.MAX_UPLOAD_MB} MB limit.")

    extracted_text = _extract_document_text(content, file.content_type)
    if not extracted_text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No readable text was found in the uploaded document.",
        )

    safe_name = (file.filename or "uploaded_report").replace("/", "_").replace("\\", "_")[:120]
    return await _analyze_and_persist(
        TextReportInput(report_text=extracted_text, language=language, file_name=safe_name),
        str(current_user["_id"]),
        db,
        file_type=file.content_type,
    )


@router.get("/history")
async def get_report_history(
    limit: int = Query(30, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """List authenticated user's analyzed report summaries (strictly owner-scoped)."""
    user_id = str(current_user["_id"])
    cursor = db["reports"].find({"user_id": user_id}).sort("created_at", -1).limit(limit)
    docs = await cursor.to_list(length=limit)
    items = []
    for d in docs:
        items.append({
            "id": str(d["_id"]),
            "file_name": d.get("file_name", "report"),
            "file_type": d.get("file_type", "text/plain"),
            "language": d.get("language", "en"),
            "title": d.get("title", "Medical Report"),
            "risk_level": d.get("risk_level", "LOW"),
            "risk_color": d.get("risk_color", "emerald"),
            "patient_summary": reveal_text_field(d.get("patient_summary", "")),
            "biomarkers": d.get("biomarkers", []),
            "critical_findings": d.get("critical_findings", []),
            "questions_for_doctor": d.get("questions_for_doctor", []),
            "lifestyle_recommendations": d.get("lifestyle_recommendations", []),
            "ai_provider": d.get("ai_provider", "deterministic_parser"),
            "created_at": d["created_at"].isoformat() if isinstance(d.get("created_at"), datetime) else str(d.get("created_at", "")),
        })
    return {"reports": items, "total": len(items)}


@router.get("/{report_id}")
async def get_report_detail(
    report_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid report ID")
    user_id = str(current_user["_id"])
    d = await db["reports"].find_one({"_id": ObjectId(report_id), "user_id": user_id})
    if not d:
        raise HTTPException(status_code=404, detail="Report not found")
    return {
        "id": str(d["_id"]),
        "file_name": d.get("file_name", "report"),
        "title": d.get("title", "Medical Report"),
        "risk_level": d.get("risk_level", "LOW"),
        "risk_color": d.get("risk_color", "emerald"),
        "patient_summary": reveal_text_field(d.get("patient_summary", "")),
        "extracted_text": reveal_text_field(d.get("extracted_text", "")),
        "biomarkers": d.get("biomarkers", []),
        "critical_findings": d.get("critical_findings", []),
        "questions_for_doctor": d.get("questions_for_doctor", []),
        "lifestyle_recommendations": d.get("lifestyle_recommendations", []),
        "created_at": d["created_at"].isoformat() if isinstance(d.get("created_at"), datetime) else str(d.get("created_at", "")),
    }


@router.delete("/{report_id}")
async def delete_report(
    report_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid report ID")
    user_id = str(current_user["_id"])
    res = await db["reports"].delete_one({"_id": ObjectId(report_id), "user_id": user_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Report not found")
    return {"message": "Report deleted"}
