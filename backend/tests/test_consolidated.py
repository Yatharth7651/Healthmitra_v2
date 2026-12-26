"""
Consolidated HealthMitra Backend Automated Test Suite.

Tests deterministic safety logic, multilingual triage (en, hi, gu, ta, mr),
lab report parsing & boundary accuracy, anti-hallucination grounding,
medicine safety reference & interactions, PHI encryption round-trip,
config validation, and API route registration without requiring live Groq or MongoDB.
"""

import os
import sys
import pytest
from cryptography.fernet import Fernet

# Ensure required env vars are set before importing app modules
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-characters-long-xyz")
os.environ.setdefault("ENCRYPTION_KEY", Fernet.generate_key().decode())
os.environ.setdefault("GROQ_API_KEY", "")
os.environ.setdefault("ASHA_REGISTRATION_PASSCODE", "TEST-ASHA-KEY")

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.api.v1.triage import generate_clinical_triage
from app.api.v1.reports import (
    TextReportInput,
    _fallback_clinical_analysis,
    _filter_grounded_biomarkers,
    Biomarker,
)
from app.api.v1.medicines import (
    list_medicines,
    get_medicine_info,
    check_interactions,
    general_info_by_condition,
)
from app.security.phi import protect_profile, reveal_profile, protect_text_field, reveal_text_field
from app.services.chat.prompts import is_emergency_text
from app.services.chat.clinical_fallback import get_emergency_response, get_clinical_fallback_response
from app.services.translation_service import translation_service


@pytest.mark.parametrize(
    "text,lang",
    [
        ("severe chest pain and cannot breathe", "en"),
        ("सीने में दर्द और सांस लेने में तकलीफ", "hi"),
        ("છાતીમાં દુખાવો અને શ્વાસ નથી લેવાતો", "gu"),
        ("छातीत दुखणे आणि श्वास घेण्यास त्रास", "mr"),
        ("நெஞ்சு வலி மற்றும் மூச்சுத் திணறல்", "ta"),
        ("snake bite happened 10 minutes ago", "en"),
    ],
)
def test_emergency_red_flags_detected_in_all_5_languages(text, lang):
    assert is_emergency_text(text) is True
    triage = generate_clinical_triage(text, language=lang)
    assert triage.urgency_level == "EMERGENCY"
    assert triage.is_emergency is True
    assert "108" in triage.emergency_contact

    chat_em = get_emergency_response(lang)
    assert chat_em["should_escalate"] is True
    assert "108" in chat_em["response"] or "१०८" in chat_em["response"]


@pytest.mark.parametrize("lang", ["en", "hi", "gu", "ta", "mr"])
def test_triage_non_emergency_no_gujarati_leakage(lang):
    res = generate_clinical_triage("mild cold and runny nose", language=lang)
    assert res.urgency_level == "SELF_CARE"
    assert res.is_emergency is False
    if lang != "gu":
        # Ensure Gujarati Unicode block is NOT leaked into other languages
        assert not any("\u0a80" <= ch <= "\u0aff" for ch in res.title)
        assert not any("\u0a80" <= ch <= "\u0aff" for ch in res.explanation)


@pytest.mark.parametrize("lang", ["en", "hi", "gu", "ta", "mr"])
def test_chat_fallback_supports_all_5_languages(lang):
    res = get_clinical_fallback_response("fever and headache", lang)
    assert res["fallback_used"] is True
    assert res["should_escalate"] is False
    assert len(res["response"]) > 40


def test_report_hba1c_and_fbs_exact_boundaries():
    # Prediabetes boundary regression test (previously bug: >5.7 and >100 marked NORMAL)
    res = _fallback_clinical_analysis(
        TextReportInput(
            report_text="HbA1c: 5.7% Fasting Blood Sugar: 100 mg/dL Hemoglobin: 10.5 g/dL",
            language="en",
        )
    )
    by_name = {b.name: b for b in res.biomarkers}
    assert by_name["Glycated Hemoglobin (HbA1c)"].status == "HIGH"
    assert by_name["Fasting Blood Sugar (FBS)"].status == "HIGH"
    assert by_name["Hemoglobin"].status == "LOW"
    assert res.risk_level == "HIGH"


def test_report_no_invented_values_on_empty_text():
    res = _fallback_clinical_analysis(
        TextReportInput(report_text="Patient advised rest and review next week.", language="en")
    )
    assert res.biomarkers == []
    assert "did not invent" in res.patient_summary.lower()


def test_report_grounding_filter_removes_hallucinated_values():
    raw = [
        Biomarker(name="Hemoglobin", value="12.5", unit="g/dL", reference_range="12-16", status="NORMAL", clinical_note="ok"),
        Biomarker(name="Platelets", value="99999", unit="/mcL", reference_range="150k-450k", status="LOW", clinical_note="fake"),
    ]
    filtered = _filter_grounded_biomarkers(raw, "Hemoglobin: 12.5 g/dL")
    assert len(filtered) == 1
    assert filtered[0].name == "Hemoglobin"


def test_phi_encryption_roundtrip():
    profile = {
        "name": "Asha Patient",
        "phone": "+919876543210",
        "emergency_contact": "+919876500000",
        "emergency_contact_name": "Ramesh",
    }
    enc = protect_profile(profile)
    assert enc["name"].startswith("enc:")
    assert enc["phone"].startswith("enc:")
    assert enc["emergency_contact"].startswith("enc:")
    assert enc["emergency_contact_name"].startswith("enc:")
    assert enc["name"] != profile["name"]

    dec = reveal_profile(enc)
    assert dec["name"] == profile["name"]
    assert dec["phone"] == profile["phone"]
    assert dec["emergency_contact"] == profile["emergency_contact"]
    assert dec["emergency_contact_name"] == profile["emergency_contact_name"]

    txt = "Mild fever for 2 days"
    enc_txt = protect_text_field(txt)
    assert enc_txt.startswith("enc:")
    assert reveal_text_field(enc_txt) == txt


def test_language_script_detection():
    assert translation_service.detect_language("મને તાવ છે") == "gu"
    assert translation_service.detect_language("எனக்கு காய்ச்சல் உள்ளது") == "ta"
    assert translation_service.detect_language("আমার জ্বর হয়েছে") == "bn"


@pytest.mark.asyncio
async def test_medicine_reference_and_interactions():
    listing = await list_medicines(search=None, med_type=None)
    assert listing["total"] >= 8
    assert "NOT a prescription" in listing["disclaimer"]

    info = await get_medicine_info("Dolo")
    assert info["medicine"]["key"] == "paracetamol"

    inter = await check_interactions("ibuprofen", "metformin")
    assert inter["severity"] == "moderate"

    unknown = await check_interactions("paracetamol", "vitamin_x")
    assert unknown["severity"] == "unknown"

    rec = await general_info_by_condition("fever")
    assert len(rec["medicines"]) >= 1


def test_fastapi_routes_registered():
    from app.main import app
    paths = {route.path for route in app.routes}
    expected = {
        "/api/health",
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/logout",
        "/api/v1/auth/me",
        "/api/v1/triage/check",
        "/api/v1/triage/history",
        "/api/v1/chatbot/message",
        "/api/v1/chatbot/sessions",
        "/api/v1/reports/upload",
        "/api/v1/reports/analyze-text",
        "/api/v1/reports/history",
        "/api/v1/hospitals/nearby",
        "/api/v1/hospitals/search",
        "/api/v1/medicines",
        "/api/v1/medicines/interactions",
        "/api/v1/patients/me/dashboard",
        "/api/v1/patients/community",
        "/api/v1/patients/community/analytics",
        "/api/v1/schemes",
    }
    missing = expected - paths
    assert not missing, f"Missing expected API routes: {missing}"


def test_scheme_kpsy_hindi_fix():
    from app.services.scheme_service import VERIFIED_SCHEMES_DATA
    kpsy = next(s for s in VERIFIED_SCHEMES_DATA if s["id"] == "gujarat-kpsy-yojana")
    hi_name = kpsy["name_localized"]["hi"]
    assert not any("\u0a80" <= ch <= "\u0aff" for ch in hi_name), "Gujarati script found in Hindi name!"
