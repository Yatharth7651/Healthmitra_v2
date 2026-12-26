"""
Medicine Information & Safety Reference API (restored and modernized from original repository).

Provides general educational information, safety precautions, warnings, and basic
interaction checks. Deliberately avoids unsafe prescriptions or individualized dosage advice.
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Query

router = APIRouter()

DISCLAIMER = (
    "Educational reference only — NOT a prescription or dosage instruction. "
    "Always consult a qualified doctor or licensed pharmacist before starting, stopping, "
    "or combining any medicine, especially for children, pregnancy, or chronic conditions."
)

MEDICINE_DATABASE: Dict[str, Dict[str, Any]] = {
    "paracetamol": {
        "key": "paracetamol",
        "name": "Paracetamol (Acetaminophen)",
        "category": "Analgesic / Antipyretic",
        "brand_examples": ["Crocin", "Dolo", "Calpol"],
        "common_uses": ["Mild to moderate fever", "Headache", "General body aches"],
        "type": "OTC",
        "safety_precautions": [
            "Read the package label carefully and avoid duplicating paracetamol across cold/flu combination products.",
            "Do not combine with alcohol or exceed label limits, as overdose can cause serious liver injury.",
            "Consult a doctor before use if you have liver disease, malnutrition, or are giving it to a child.",
        ],
        "common_warnings": ["Liver injury risk in overdose", "Rare allergic skin reactions"],
        "when_to_consult": "Consult a doctor if fever lasts more than 3 days, exceeds 102°F, or pain worsens.",
    },
    "ors": {
        "key": "ors",
        "name": "ORS (Oral Rehydration Salts)",
        "category": "Electrolyte Replacement",
        "brand_examples": ["Electral", "WHO ORS"],
        "common_uses": ["Dehydration", "Diarrhea", "Vomiting", "Heat exhaustion"],
        "type": "OTC",
        "safety_precautions": [
            "Dissolve only in the exact volume of clean drinking water stated on the packet.",
            "Discard prepared solution after 24 hours.",
            "Sip slowly if experiencing nausea.",
        ],
        "common_warnings": ["Seek medical care for severe dehydration, persistent vomiting, or kidney/heart restrictions."],
        "when_to_consult": "Consult a doctor promptly if diarrhea lasts >24 hours, stools contain blood, or the person is drowsy/unable to keep fluids down.",
    },
    "ibuprofen": {
        "key": "ibuprofen",
        "name": "Ibuprofen (NSAID)",
        "category": "Anti-inflammatory / Pain Reliever",
        "brand_examples": ["Brufen", "Ibugesic"],
        "common_uses": ["Pain", "Inflammation", "Fever", "Muscle aches"],
        "type": "OTC / Caution",
        "safety_precautions": [
            "Take with food or water to reduce stomach irritation.",
            "Avoid if you have stomach ulcers, kidney disease, asthma triggered by NSAIDs, or suspected dengue fever.",
            "Avoid during pregnancy (especially third trimester) unless explicitly advised by a doctor.",
        ],
        "common_warnings": ["Stomach bleeding/ulcer risk", "Kidney strain when dehydrated", "Avoid in suspected dengue due to bleeding risk"],
        "when_to_consult": "Always ask a doctor or pharmacist before use if taking blood thinners, BP medicines, or diabetes drugs.",
    },
    "cetirizine": {
        "key": "cetirizine",
        "name": "Cetirizine",
        "category": "Antihistamine",
        "brand_examples": ["Alerid", "Cetzine"],
        "common_uses": ["Seasonal allergies", "Sneezing", "Runny nose", "Mild hives/itching"],
        "type": "OTC",
        "safety_precautions": [
            "May cause drowsiness; use caution before driving or operating machinery.",
            "Avoid alcohol while taking antihistamines.",
            "Adjustments may be needed in kidney impairment.",
        ],
        "common_warnings": ["Drowsiness", "Dry mouth", "Mild fatigue"],
        "when_to_consult": "Seek emergency care immediately (108) for throat swelling, difficulty breathing, or severe allergic reaction (anaphylaxis).",
    },
    "omeprazole": {
        "key": "omeprazole",
        "name": "Omeprazole",
        "category": "Proton Pump Inhibitor (Acidity)",
        "brand_examples": ["Omez", "Ocid"],
        "common_uses": ["Acid reflux / GERD", "Heartburn", "Doctor-directed stomach ulcer care"],
        "type": "OTC (short-term) / Prescription",
        "safety_precautions": [
            "Intended for short-term self-care unless supervised by a doctor.",
            "May interact with certain heart/blood-thinner medicines.",
            "Do not mask persistent digestive pain without clinical evaluation.",
        ],
        "common_warnings": ["Long-term unsupervised use can affect vitamin B12, magnesium, or bone health."],
        "when_to_consult": "See a doctor if you have trouble swallowing, black stools, unexplained weight loss, or persistent heartburn >2 weeks.",
    },
    "antacid": {
        "key": "antacid",
        "name": "Antacids (Aluminum/Magnesium Hydroxide, Simethicone)",
        "category": "Acid Neutralizer",
        "brand_examples": ["Gelusil", "Digene"],
        "common_uses": ["Occasional acidity", "Indigestion", "Heartburn", "Gas"],
        "type": "OTC",
        "safety_precautions": [
            "Keep a gap between antacids and other oral medications because they can reduce absorption.",
            "Check with a doctor if you have kidney disease.",
        ],
        "common_warnings": ["Not for chest pain evaluation — rule out cardiac causes if pain radiates or causes sweating/breathlessness."],
        "when_to_consult": "Consult a doctor if symptoms occur frequently or do not resolve quickly.",
    },
    "azithromycin": {
        "key": "azithromycin",
        "name": "Azithromycin",
        "category": "Antibiotic (Macrolide)",
        "brand_examples": ["Azithral", "Azee"],
        "common_uses": ["Specific doctor-diagnosed bacterial infections"],
        "type": "Prescription Only",
        "safety_precautions": [
            "DO NOT self-medicate with antibiotics. Antibiotics do NOT treat viral colds or flu.",
            "Misuse contributes to dangerous antimicrobial resistance.",
            "Must only be taken when prescribed by a qualified physician.",
        ],
        "common_warnings": ["Prescription required", "Stomach upset", "Rare heart rhythm interactions"],
        "when_to_consult": "Visit a doctor for proper diagnosis before taking any antibiotic.",
    },
    "metformin": {
        "key": "metformin",
        "name": "Metformin",
        "category": "Antidiabetic (Biguanide)",
        "brand_examples": ["Glycomet", "Glucophage"],
        "common_uses": ["Type 2 Diabetes management (under medical supervision)"],
        "type": "Prescription Only",
        "safety_precautions": [
            "Requires a physician's prescription and periodic kidney function monitoring.",
            "Do not start, stop, or adjust dose without consulting your doctor.",
        ],
        "common_warnings": ["Prescription required", "May cause stomach upset; discuss kidney health with your doctor."],
        "when_to_consult": "Consult your physician or diabetologist for blood sugar targets and treatment adjustments.",
    },
    "amoxicillin": {
        "key": "amoxicillin",
        "name": "Amoxicillin",
        "category": "Antibiotic (Penicillin)",
        "brand_examples": ["Mox", "Novamox"],
        "common_uses": ["Specific doctor-diagnosed bacterial infections"],
        "type": "Prescription Only",
        "safety_precautions": [
            "Inform your doctor of any penicillin or antibiotic allergy.",
            "Never self-prescribe for viral coughs, colds, or fevers.",
        ],
        "common_warnings": ["Prescription required", "Severe allergy risk in penicillin-sensitive individuals"],
        "when_to_consult": "Always seek medical evaluation before using any antibiotic.",
    },
}

DRUG_INTERACTIONS = {
    ("paracetamol", "ibuprofen"): {
        "severity": "low",
        "summary": "No major direct interaction for short-term supervised use, but avoid taking multi-ingredient products that duplicate either drug.",
        "guidance": "Consult a pharmacist or doctor if combining for fever/pain, especially in children or people with liver/kidney conditions.",
    },
    ("ibuprofen", "metformin"): {
        "severity": "moderate",
        "summary": "NSAIDs like ibuprofen may affect kidney function, which is important when taking metformin.",
        "guidance": "Consult your doctor or pharmacist before combining these medicines.",
    },
    ("ibuprofen", "azithromycin"): {
        "severity": "low",
        "summary": "No major direct interaction, though both can irritate the stomach.",
        "guidance": "Ask your doctor before taking non-prescribed pain relievers alongside prescribed antibiotics.",
    },
    ("omeprazole", "metformin"): {
        "severity": "low",
        "summary": "Generally compatible; long-term acid-suppressor use with metformin may lower vitamin B12 levels.",
        "guidance": "Discuss periodic vitamin B12 monitoring with your doctor if taking both long term.",
    },
    ("cetirizine", "paracetamol"): {
        "severity": "low",
        "summary": "Commonly present together in OTC cold formulations — watch carefully to avoid double-dosing.",
        "guidance": "Check active ingredient labels on all cold medicines before combining.",
    },
}


@router.get("")
async def list_medicines(
    search: Optional[str] = Query(default=None, description="Filter by generic name, brand example, or use"),
    med_type: Optional[str] = Query(default=None, description="Filter by OTC or Prescription"),
):
    """List general medicine safety reference entries."""
    items: List[Dict[str, Any]] = []
    q = (search or "").strip().lower()
    t = (med_type or "").strip().lower()

    for med in MEDICINE_DATABASE.values():
        if t and t != "all" and t not in med["type"].lower():
            continue
        if q:
            haystack = " ".join([
                med["name"],
                med["category"],
                " ".join(med["brand_examples"]),
                " ".join(med["common_uses"]),
            ]).lower()
            if q not in haystack:
                continue
        items.append(med)

    return {"medicines": items, "total": len(items), "disclaimer": DISCLAIMER}


@router.get("/info/{medicine_name}")
async def get_medicine_info(medicine_name: str):
    """Look up safety reference details for a medicine by generic or brand example."""
    q = medicine_name.strip().lower()
    if q in MEDICINE_DATABASE:
        return {"medicine": MEDICINE_DATABASE[q], "disclaimer": DISCLAIMER}

    for key, info in MEDICINE_DATABASE.items():
        if q in key or key in q or q in info["name"].lower():
            return {"medicine": info, "disclaimer": DISCLAIMER}
        if any(q in b.lower() for b in info["brand_examples"]):
            return {"medicine": info, "disclaimer": DISCLAIMER}

    raise HTTPException(status_code=404, detail="Medicine not found in the reference database.")


@router.get("/interactions")
async def check_interactions(
    medicine1: str = Query(..., min_length=2, max_length=100),
    medicine2: str = Query(..., min_length=2, max_length=100),
):
    """Check basic reference interaction notes between two medicines."""
    m1 = medicine1.strip().lower()
    m2 = medicine2.strip().lower()
    if m1 == m2:
        return {
            "medicine1": medicine1,
            "medicine2": medicine2,
            "severity": "info",
            "summary": "You selected the same medicine twice. Never double-dose any medication.",
            "guidance": "Consult a pharmacist if unsure about your medication list.",
            "disclaimer": DISCLAIMER,
        }

    pair = DRUG_INTERACTIONS.get((m1, m2)) or DRUG_INTERACTIONS.get((m2, m1))
    if pair:
        return {"medicine1": medicine1, "medicine2": medicine2, **pair, "disclaimer": DISCLAIMER}

    return {
        "medicine1": medicine1,
        "medicine2": medicine2,
        "severity": "unknown",
        "summary": f"No interaction entry is stored in HealthMitra's compact reference for '{medicine1}' and '{medicine2}'. Lack of a listing does NOT mean the combination is safe.",
        "guidance": "Always consult a qualified doctor or licensed pharmacist before combining medicines.",
        "disclaimer": DISCLAIMER,
    }


@router.get("/recommend")
async def general_info_by_condition(
    condition: str = Query(..., min_length=2, max_length=120),
):
    """Return general educational reference items linked to a symptom/topic (never a prescription)."""
    c = condition.strip().lower()
    matches = [
        med for med in MEDICINE_DATABASE.values()
        if any(c in use.lower() or use.lower() in c for use in med["common_uses"])
    ]
    return {
        "condition": condition,
        "medicines": matches,
        "note": "No prescription or individualized dosage is provided. Please consult a qualified doctor."
        if not matches
        else "General educational overview only — confirm suitability with a doctor or pharmacist.",
        "disclaimer": DISCLAIMER,
    }
