"""
Idempotent local demo account seeder for HealthMitra 3.0.

Creates:
  - Demo Patient:     patient@healthmitra.com / Patient@2026
  - Demo ASHA Worker: asha@healthmitra.com / AshaWorker@2026

Populates realistic Fernet-encrypted profile, triage history, lab report history,
chatbot session, and ASHA worker village resident records (clearly marked demo).

Run from backend/:
    .\\.venv\\Scripts\\python.exe scripts\\seed_demo_accounts.py
"""

import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.db.mongodb import connect_to_mongo, close_mongo_connection, get_database
from app.security.auth import get_password_hash
from app.security.phi import (
    protect_profile,
    protect_chat_message,
    protect_medical_record,
    protect_text_field,
)


async def seed_demo():
    await connect_to_mongo()
    db = get_database()
    now = datetime.now(timezone.utc)

    # ── 1. Demo Patient Account ──────────────────────────────────────
    patient_email = "patient@healthmitra.com"
    patient_user = await db["users"].find_one({"email": patient_email})
    if not patient_user:
        res = await db["users"].insert_one({
            "email": patient_email,
            "full_name": "Priya Patel (Demo Patient)",
            "role": "patient",
            "asha_worker_id": None,
            "hashed_password": get_password_hash("Patient@2026"),
            "created_at": now,
            "updated_at": now,
        })
        patient_uid = str(res.inserted_id)
    else:
        await db["users"].update_one(
            {"_id": patient_user["_id"]},
            {"$set": {
                "full_name": "Priya Patel (Demo Patient)",
                "role": "patient",
                "hashed_password": get_password_hash("Patient@2026"),
                "updated_at": now,
            }},
        )
        patient_uid = str(patient_user["_id"])

    # Encrypted patient profile
    patient_profile = protect_profile({
        "user_id": patient_uid,
        "name": "Priya Patel",
        "age": 32,
        "gender": "female",
        "language": "en",
        "phone": "+919876543210",
        "location": "Navrangpura, Ahmedabad",
        "district": "Ahmedabad",
        "state": "Gujarat",
        "blood_group": "B+",
        "emergency_contact": "+919876500001",
        "emergency_contact_name": "Ramesh Patel",
        "known_diseases": ["Mild Anemia"],
        "allergies": ["None reported"],
        "current_medicines": ["Iron & Folic Acid supplement (prescribed)"],
        "pregnancy_status": False,
        "medical_history": [
            protect_medical_record({
                "date": now - timedelta(days=5),
                "symptoms": ["fatigue", "mild dizziness"],
                "ai_diagnosis": "Possible mild anemia — advised CBC check",
                "confidence": 0.80,
                "recommended_action": "Consult General Physician with CBC report",
                "language": "en",
            })
        ],
        "updated_at": now,
    })
    await db["patients"].update_one(
        {"user_id": patient_uid},
        {"$set": patient_profile, "$setOnInsert": {"created_at": now}},
        upsert=True,
    )

    # Clear old demo items for this patient so reruns stay clean
    await db["triage_records"].delete_many({"user_id": patient_uid})
    await db["reports"].delete_many({"user_id": patient_uid})
    await db["chat_sessions"].delete_many({"user_id": patient_uid})

    await db["triage_records"].insert_many([
        {
            "user_id": patient_uid,
            "symptoms": protect_text_field("mild cold, runny nose and slight sore throat"),
            "language": "en",
            "age": 32,
            "gender": "female",
            "duration": "2 days",
            "urgency_level": "SELF_CARE",
            "urgency_color": "green",
            "is_emergency": False,
            "title": "Mild Symptoms — Home Care & Monitoring",
            "explanation": protect_text_field(
                "Your described symptoms appear mild and suitable for supportive home care. Monitor closely and visit a clinic if they persist beyond 2–3 days."
            ),
            "recommended_specialist": "General Physician (if no improvement in 2–3 days)",
            "ai_provider": "deterministic_rules",
            "fallback_used": False,
            "created_at": now - timedelta(days=2),
        },
        {
            "user_id": patient_uid,
            "symptoms": protect_text_field("persistent fatigue and occasional dizziness"),
            "language": "en",
            "age": 32,
            "gender": "female",
            "duration": "1 week",
            "urgency_level": "ROUTINE",
            "urgency_color": "blue",
            "is_emergency": False,
            "title": "Routine Medical Consultation Recommended",
            "explanation": protect_text_field(
                "Schedule a routine OPD visit with a qualified physician for CBC and nutritional evaluation."
            ),
            "recommended_specialist": "General Physician / Internal Medicine",
            "ai_provider": "deterministic_rules",
            "fallback_used": False,
            "created_at": now - timedelta(days=5),
        },
    ])

    await db["reports"].insert_many([
        {
            "user_id": patient_uid,
            "file_name": "demo_cbc_panel.txt",
            "file_type": "text/plain",
            "language": "en",
            "title": "Laboratory Report Educational Summary",
            "risk_level": "MODERATE",
            "risk_color": "amber",
            "extracted_text": protect_text_field("Hemoglobin: 10.5 g/dL, WBC: 7,200 /mcL, Platelets: 245,000 /mcL"),
            "patient_summary": protect_text_field(
                "3 lab values extracted (Demo). Hemoglobin (10.5 g/dL) is below typical adult reference range (12.0 - 16.0). Please review with your doctor."
            ),
            "biomarkers": [
                {"name": "Hemoglobin", "value": "10.5", "unit": "g/dL", "reference_range": "12.0 - 16.0", "status": "LOW", "clinical_note": "Below typical reference range (may suggest anemia)."},
                {"name": "White Blood Cell Count (WBC)", "value": "7,200", "unit": "/mcL", "reference_range": "4,500 - 11,000", "status": "NORMAL", "clinical_note": "Within typical reference range."},
                {"name": "Platelet Count", "value": "245,000", "unit": "/mcL", "reference_range": "150,000 - 450,000", "status": "NORMAL", "clinical_note": "Within typical clotting reference range."},
            ],
            "critical_findings": ["Hemoglobin: 10.5 g/dL is below typical range (12.0 - 16.0)."],
            "questions_for_doctor": ["Should I check ferritin or iron studies?", "What dietary changes help support hemoglobin levels?"],
            "lifestyle_recommendations": ["Include iron-rich foods with vitamin C after consulting your physician."],
            "ai_provider": "deterministic_parser",
            "created_at": now - timedelta(days=4),
        },
        {
            "user_id": patient_uid,
            "file_name": "demo_glucose_panel.txt",
            "file_type": "text/plain",
            "language": "en",
            "title": "Laboratory Report Educational Summary",
            "risk_level": "HIGH",
            "risk_color": "red",
            "extracted_text": protect_text_field("Fasting Blood Sugar: 112 mg/dL, HbA1c: 6.1%"),
            "patient_summary": protect_text_field(
                "2 lab values extracted (Demo). Both Fasting Blood Sugar (112 mg/dL) and HbA1c (6.1%) fall in the borderline/prediabetes range. Consult your doctor."
            ),
            "biomarkers": [
                {"name": "Fasting Blood Sugar (FBS)", "value": "112", "unit": "mg/dL", "reference_range": "70 - 99", "status": "HIGH", "clinical_note": "100–125 mg/dL is typically borderline/prediabetes."},
                {"name": "Glycated Hemoglobin (HbA1c)", "value": "6.1", "unit": "%", "reference_range": "< 5.7", "status": "HIGH", "clinical_note": "5.7–6.4% indicates prediabetes range."},
            ],
            "critical_findings": [
                "Fasting Blood Sugar (FBS): 112 mg/dL is above typical range (70 - 99).",
                "Glycated Hemoglobin (HbA1c): 6.1 % is above typical range (< 5.7).",
            ],
            "questions_for_doctor": ["Do I need a repeat fasting glucose test?", "What lifestyle plan is safest for me?"],
            "lifestyle_recommendations": ["Prioritize balanced meals, regular walking, and routine follow-up."],
            "ai_provider": "deterministic_parser",
            "created_at": now - timedelta(days=1),
        },
    ])

    chat_msgs = [
        protect_chat_message({
            "user_message": "I have mild fever and headache since morning.",
            "ai_response": (
                "Fever and headache are commonly linked to viral infections, fatigue, or seasonal illness:\n\n"
                "1. **Adequate Rest**: Prioritize sleep and avoid strenuous activity.\n"
                "2. **Hydration**: Drink clean boiled water, ORS, coconut water, or warm soups.\n"
                "3. **Cool Compress**: Apply a cool damp cloth to the forehead if temperature rises.\n"
                "4. **Light Meals**: Eat easy-to-digest foods such as porridge or khichdi."
            ),
            "language": "en",
            "confidence": 0.78,
            "ai_diagnosis": "Possible Viral Fever / Headache",
            "should_escalate": False,
        }),
        protect_chat_message({
            "user_message": "What foods help with general nutrition?",
            "ai_response": (
                "HealthMitra General Wellness Guidance:\n\n"
                "1. **Balanced Diet**: Include leafy vegetables, seasonal fruits, lentils, and whole grains.\n"
                "2. **Hydration**: Drink 8–10 glasses of clean water daily.\n"
                "3. **Rest**: Aim for 7–8 hours of sleep every night."
            ),
            "language": "en",
            "confidence": 0.78,
            "ai_diagnosis": "General Health Guidance",
            "should_escalate": False,
        }),
    ]
    await db["chat_sessions"].insert_one({
        "user_id": patient_uid,
        "session_id": "demo_session_priya_001",
        "title": "Fever, headache & nutrition (Demo)",
        "language": "en",
        "messages": chat_msgs,
        "created_at": now - timedelta(days=2),
        "updated_at": now - timedelta(days=1),
    })

    # ── 2. Demo ASHA Worker Account ──────────────────────────────────
    asha_email = "asha@healthmitra.com"
    asha_user = await db["users"].find_one({"email": asha_email})
    if not asha_user:
        res = await db["users"].insert_one({
            "email": asha_email,
            "full_name": "Meena Ben Parmar (Demo ASHA)",
            "role": "asha_worker",
            "asha_worker_id": "ASHA-GJ-0412",
            "hashed_password": get_password_hash("AshaWorker@2026"),
            "created_at": now,
            "updated_at": now,
        })
        asha_uid = str(res.inserted_id)
    else:
        await db["users"].update_one(
            {"_id": asha_user["_id"]},
            {"$set": {
                "full_name": "Meena Ben Parmar (Demo ASHA)",
                "role": "asha_worker",
                "asha_worker_id": "ASHA-GJ-0412",
                "hashed_password": get_password_hash("AshaWorker@2026"),
                "updated_at": now,
            }},
        )
        asha_uid = str(asha_user["_id"])

    asha_profile = protect_profile({
        "user_id": asha_uid,
        "name": "Meena Ben Parmar",
        "age": 38,
        "gender": "female",
        "language": "gu",
        "phone": "+919825012345",
        "location": "Sanand PHC — Ward 4",
        "district": "Ahmedabad",
        "state": "Gujarat",
        "blood_group": "O+",
        "emergency_contact": "108",
        "updated_at": now,
    })
    await db["patients"].update_one(
        {"user_id": asha_uid},
        {"$set": asha_profile, "$setOnInsert": {"created_at": now}},
        upsert=True,
    )

    # Seed 4 demo villagers assigned strictly to this ASHA worker
    demo_villagers = [
        {
            "user_id": "demo_villager_001",
            "name": "Shakuntala Ben Solanki",
            "age": 26,
            "gender": "female",
            "phone": "9876511101",
            "village": "Sanand Rural — Ward 4",
            "primary_condition": "Antenatal Care (2nd Trimester)",
            "risk_level": "URGENT",
            "language": "gu",
            "pregnancy_status": True,
            "home_visits": [{
                "date": (now - timedelta(days=3)).isoformat(),
                "bp": "138/88 mmHg",
                "blood_sugar": "108 mg/dL",
                "temperature": "98.6 °F",
                "weight": "61 kg",
                "hemoglobin": "10.2 g/dL",
                "notes": "Mild pedal edema noted; advised PHC ANC review.",
                "action_taken": "Iron tablets verified & PHC visit scheduled",
                "follow_up_date": (now + timedelta(days=4)).strftime("%Y-%m-%d"),
            }],
        },
        {
            "user_id": "demo_villager_002",
            "name": "Dinesh Bhai Thakor",
            "age": 58,
            "gender": "male",
            "phone": "9876511102",
            "village": "Sanand Rural — Ward 2",
            "primary_condition": "Chest discomfort & breathlessness",
            "risk_level": "EMERGENCY",
            "language": "gu",
            "pregnancy_status": False,
            "home_visits": [{
                "date": (now - timedelta(hours=6)).isoformat(),
                "bp": "162/98 mmHg",
                "blood_sugar": "195 mg/dL",
                "temperature": "98.8 °F",
                "weight": "74 kg",
                "hemoglobin": "13.1 g/dL",
                "notes": "Immediate referral advised for cardiac evaluation.",
                "action_taken": "108 referral slip prepared",
                "follow_up_date": now.strftime("%Y-%m-%d"),
            }],
        },
        {
            "user_id": "demo_villager_003",
            "name": "Kavita Ben Gohil",
            "age": 29,
            "gender": "female",
            "phone": "9876511103",
            "village": "Sanand Rural — Ward 4",
            "primary_condition": "Postnatal Care & Immunization",
            "risk_level": "NORMAL",
            "language": "hi",
            "pregnancy_status": False,
            "home_visits": [],
        },
        {
            "user_id": "demo_villager_004",
            "name": "Harish Kumar Vaghela",
            "age": 46,
            "gender": "male",
            "phone": "9876511104",
            "village": "Makansar — Ward 1",
            "primary_condition": "Routine Hypertension Follow-up",
            "risk_level": "NORMAL",
            "language": "gu",
            "pregnancy_status": False,
            "home_visits": [],
        },
    ]

    for v in demo_villagers:
        doc = protect_profile({
            **v,
            "asha_id": asha_uid,
            "location": v["village"],
            "medical_history": [],
            "updated_at": now,
        })
        await db["patients"].update_one(
            {"user_id": v["user_id"]},
            {"$set": doc, "$setOnInsert": {"created_at": now}},
            upsert=True,
        )

    print("DEMO_ACCOUNTS_READY")
    print(f"  PATIENT:     {patient_email} / Patient@2026 (uid={patient_uid})")
    print(f"  ASHA WORKER: {asha_email} / AshaWorker@2026 (uid={asha_uid}, villagers={len(demo_villagers)})")
    await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(seed_demo())
