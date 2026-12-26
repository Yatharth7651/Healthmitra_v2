"""
Patient & ASHA Worker API routes — profile, medical history, dashboard stats, community roster.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from typing import Literal, Optional, List

from app.security.roles import get_current_user, require_role
from app.services.patient_service import patient_service

router = APIRouter(prefix="/patients", tags=["Patients"])

SupportedLang = Literal["en", "hi", "gu", "ta", "mr", "bn"]


class ProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=200)
    age: Optional[int] = Field(default=None, ge=0, le=120)
    gender: Optional[str] = Field(default=None, max_length=32)
    language: Optional[SupportedLang] = None
    phone: Optional[str] = Field(default=None, max_length=32)
    location: Optional[str] = Field(default=None, max_length=200)
    district: Optional[str] = Field(default=None, max_length=120)
    state: Optional[str] = Field(default=None, max_length=120)
    blood_group: Optional[str] = Field(default=None, max_length=16)
    emergency_contact: Optional[str] = Field(default=None, max_length=32)
    emergency_contact_name: Optional[str] = Field(default=None, max_length=120)
    known_diseases: Optional[List[str]] = Field(default=None, max_length=30)
    allergies: Optional[List[str]] = Field(default=None, max_length=30)
    current_medicines: Optional[List[str]] = Field(default=None, max_length=30)
    pregnancy_status: Optional[bool] = None


class MedicalRecordCreate(BaseModel):
    symptoms: List[str] = Field(default_factory=list, max_length=20)
    ai_diagnosis: str = Field(default="", max_length=500)
    confidence: float = Field(default=0.0, ge=0, le=1)
    recommended_action: str = Field(default="", max_length=2000)
    language: SupportedLang = "en"


def _uid(current_user: dict) -> str:
    return current_user.get("user_id") or str(current_user.get("_id", ""))


@router.get("/me")
async def get_my_profile(current_user: dict = Depends(get_current_user)):
    email = current_user.get("email", "")
    name = current_user.get("full_name", "") or current_user.get("name", "")
    return await patient_service.get_or_create_profile(user_id=_uid(current_user), name=name, email=email)


@router.put("/me")
async def update_my_profile(
    data: ProfileUpdate,
    current_user: dict = Depends(get_current_user),
):
    update_data = data.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No valid fields to update")
    return await patient_service.update_profile(_uid(current_user), update_data)


@router.get("/me/medical-history")
async def get_my_medical_history(
    limit: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(get_current_user),
):
    history = await patient_service.get_medical_history(_uid(current_user), limit=limit)
    return {"records": history, "total": len(history)}


@router.post("/me/add-record")
async def add_medical_record(
    data: MedicalRecordCreate,
    current_user: dict = Depends(get_current_user),
):
    record = await patient_service.add_medical_record(
        user_id=_uid(current_user),
        symptoms=data.symptoms,
        ai_diagnosis=data.ai_diagnosis,
        confidence=data.confidence,
        recommended_action=data.recommended_action,
        language=data.language,
    )
    return {"message": "Record added", "record": record}


@router.get("/me/chat-history")
async def get_my_chat_history(
    limit: int = Query(20, ge=1, le=200),
    current_user: dict = Depends(get_current_user),
):
    sessions = await patient_service.get_chat_history(_uid(current_user), limit=limit)
    return {"sessions": sessions, "total": len(sessions)}


@router.get("/me/dashboard")
async def get_dashboard_stats(
    current_user: dict = Depends(get_current_user),
):
    email = current_user.get("email", "")
    name = current_user.get("full_name", "") or current_user.get("name", "")
    return await patient_service.get_dashboard_stats(_uid(current_user), name=name, email=email)


# ── ASHA Worker Community Endpoints (strictly scoped by asha_id) ─────────

class CommunityPatientCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    age: Optional[int] = Field(default=None, ge=0, le=120)
    gender: Optional[str] = Field(default=None, max_length=32)
    phone: Optional[str] = Field(default=None, max_length=32)
    village: Optional[str] = Field(default="Primary Ward", max_length=200)
    primary_condition: Optional[str] = Field(default="Routine Checkup", max_length=200)
    risk_level: Optional[Literal["NORMAL", "URGENT", "EMERGENCY"]] = "NORMAL"
    language: Optional[SupportedLang] = "gu"


class CommunityPatientUpdate(BaseModel):
    risk_level: Optional[Literal["NORMAL", "URGENT", "EMERGENCY"]] = None
    primary_condition: Optional[str] = Field(default=None, max_length=200)
    village: Optional[str] = Field(default=None, max_length=200)
    notes: Optional[str] = Field(default=None, max_length=1000)
    age: Optional[int] = Field(default=None, ge=0, le=120)
    phone: Optional[str] = Field(default=None, max_length=32)
    vitals: Optional[dict] = None


class CommunityVisitCreate(BaseModel):
    bp: Optional[str] = Field(default=None, max_length=32)
    blood_sugar: Optional[str] = Field(default=None, max_length=32)
    temperature: Optional[str] = Field(default=None, max_length=32)
    weight: Optional[str] = Field(default=None, max_length=32)
    hemoglobin: Optional[str] = Field(default=None, max_length=32)
    notes: Optional[str] = Field(default="", max_length=1000)
    action_taken: Optional[str] = Field(default="Field visit vitals logged", max_length=300)
    follow_up_date: Optional[str] = Field(default=None, max_length=64)
    risk_level: Optional[Literal["NORMAL", "URGENT", "EMERGENCY"]] = None


@router.get("/community/analytics")
async def get_community_analytics(
    current_user: dict = Depends(require_role("asha_worker")),
):
    is_admin = current_user.get("role") == "admin"
    return await patient_service.get_community_analytics(asha_id=_uid(current_user), is_admin=is_admin)


@router.get("/community")
async def get_community_patients(
    limit: int = Query(50, ge=1, le=100),
    current_user: dict = Depends(require_role("asha_worker")),
):
    is_admin = current_user.get("role") == "admin"
    patients = await patient_service.get_community_patients(
        asha_id=_uid(current_user), limit=limit, is_admin=is_admin
    )
    return {"patients": patients, "total": len(patients)}


@router.post("/community/register")
async def register_community_patient(
    data: CommunityPatientCreate,
    current_user: dict = Depends(require_role("asha_worker")),
):
    patient = await patient_service.register_community_patient(
        asha_id=_uid(current_user), data=data.model_dump()
    )
    return {"message": "Village patient registered successfully", "patient": patient}


@router.patch("/community/{patient_id}")
async def update_community_patient(
    patient_id: str,
    data: CommunityPatientUpdate,
    current_user: dict = Depends(require_role("asha_worker")),
):
    is_admin = current_user.get("role") == "admin"
    updated = await patient_service.update_community_patient(
        patient_id, data.model_dump(exclude_unset=True), asha_id=_uid(current_user), is_admin=is_admin
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Patient record not found or access denied")
    return {"message": "Patient record updated successfully", "patient": updated}


@router.delete("/community/{patient_id}")
async def delete_community_patient(
    patient_id: str,
    current_user: dict = Depends(require_role("asha_worker")),
):
    is_admin = current_user.get("role") == "admin"
    deleted = await patient_service.delete_community_patient(
        patient_id, asha_id=_uid(current_user), is_admin=is_admin
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="Patient record not found or access denied")
    return {"message": "Patient discharged from community roster successfully"}


@router.post("/community/{patient_id}/visit")
async def log_community_visit(
    patient_id: str,
    data: CommunityVisitCreate,
    current_user: dict = Depends(require_role("asha_worker")),
):
    is_admin = current_user.get("role") == "admin"
    entry = await patient_service.record_community_visit(
        patient_id, data.model_dump(), asha_id=_uid(current_user), is_admin=is_admin
    )
    if not entry:
        raise HTTPException(status_code=404, detail="Patient record not found or access denied")
    return {"message": "Visit observation recorded successfully", "visit": entry}
