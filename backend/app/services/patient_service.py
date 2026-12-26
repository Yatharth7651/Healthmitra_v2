"""
Patient Service — encrypted profile CRUD, medical history, cross-module dashboard stats,
and tenant-scoped ASHA Worker community operations.
"""

from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
import uuid
from bson import ObjectId

from app.db.mongodb import get_database
from app.security.phi import (
    protect_medical_record,
    protect_profile,
    reveal_medical_record,
    reveal_chat_messages,
    reveal_medical_history,
    reveal_profile,
)


class PatientService:
    def __init__(self):
        self.collection_name = "patients"

    async def _get_collection(self):
        return get_database()[self.collection_name]

    # ── Profile CRUD ────────────────────────────────────────────────

    async def get_or_create_profile(self, user_id: str, name: str = "", email: str = "") -> Dict:
        collection = await self._get_collection()
        profile = await collection.find_one({"user_id": user_id})

        if not profile:
            now = datetime.now(timezone.utc)
            profile = {
                "user_id": user_id,
                "name": name or (email.split("@")[0] if email else user_id),
                "age": None,
                "gender": None,
                "language": "en",
                "phone": None,
                "location": None,
                "district": None,
                "state": None,
                "blood_group": None,
                "emergency_contact": None,
                "emergency_contact_name": None,
                "known_diseases": [],
                "allergies": [],
                "current_medicines": [],
                "pregnancy_status": False,
                "medical_history": [],
                "created_at": now,
                "updated_at": now,
            }
            stored_profile = protect_profile(profile)
            result = await collection.insert_one(stored_profile)
            profile["_id"] = result.inserted_id

        profile = reveal_profile(profile)
        profile["id"] = str(profile.pop("_id"))
        return profile

    async def get_profile(self, user_id: str) -> Optional[Dict]:
        collection = await self._get_collection()
        profile = await collection.find_one({"user_id": user_id})
        if profile:
            profile = reveal_profile(profile)
            profile["id"] = str(profile.pop("_id"))
        return profile

    async def update_profile(self, user_id: str, data: Dict[str, Any]) -> Optional[Dict]:
        collection = await self._get_collection()
        protected = protect_profile(data)
        protected["updated_at"] = datetime.now(timezone.utc)

        await collection.update_one(
            {"user_id": user_id},
            {"$set": protected},
            upsert=True,
        )
        return await self.get_profile(user_id)

    # ── Medical History ─────────────────────────────────────────────

    async def add_medical_record(
        self,
        user_id: str,
        symptoms: List[str],
        ai_diagnosis: str,
        confidence: float,
        recommended_action: str = "",
        language: str = "en",
    ) -> Dict:
        collection = await self._get_collection()
        record = {
            "date": datetime.now(timezone.utc),
            "symptoms": symptoms,
            "ai_diagnosis": ai_diagnosis,
            "confidence": confidence,
            "recommended_action": recommended_action,
            "language": language,
        }
        protected = protect_medical_record(record)
        await collection.update_one(
            {"user_id": user_id},
            {
                "$push": {"medical_history": protected},
                "$set": {"updated_at": datetime.now(timezone.utc)},
            },
            upsert=True,
        )
        return reveal_medical_record(protected)

    async def get_medical_history(self, user_id: str, limit: int = 50) -> List[Dict]:
        collection = await self._get_collection()
        profile = await collection.find_one({"user_id": user_id}, {"medical_history": 1})
        if not profile or "medical_history" not in profile:
            return []
        history = reveal_medical_history(profile["medical_history"])
        history.sort(key=lambda r: str(r.get("date", "")), reverse=True)
        return history[:limit]

    async def get_chat_history(self, user_id: str, limit: int = 20) -> List[Dict]:
        collection = await self._get_collection()
        profile = await collection.find_one(
            {"user_id": user_id},
            {"chat_history": 1, "created_at": 1},
        )
        if not profile or not profile.get("chat_history"):
            return []
        messages = reveal_chat_messages(profile["chat_history"])
        return [{
            "id": str(profile["_id"]),
            "user_id": user_id,
            "messages": messages[-limit:],
            "created_at": messages[-1].get("timestamp", profile.get("created_at")),
        }]

    # ── Unified Dashboard Stats ─────────────────────────────────────

    async def get_dashboard_stats(
        self, user_id: str, name: str = "", email: str = ""
    ) -> Dict[str, Any]:
        db = get_database()
        profile = await self.get_or_create_profile(user_id, name=name, email=email)

        chat_sessions_count = await db["chat_sessions"].count_documents({"user_id": user_id})
        triage_count = await db["triage_records"].count_documents({"user_id": user_id})
        reports_count = await db["reports"].count_documents({"user_id": user_id})

        legacy_messages = profile.get("chat_history", []) if profile else []
        medical_history = profile.get("medical_history", []) if profile else []
        consultation_count = max(chat_sessions_count, len(legacy_messages))
        last_visit = legacy_messages[-1].get("timestamp") if legacy_messages else None

        # Retrieve latest triage timestamp if available
        latest_triage = await db["triage_records"].find_one(
            {"user_id": user_id},
            {"created_at": 1},
            sort=[("created_at", -1)],
        )
        if latest_triage and latest_triage.get("created_at"):
            last_visit = latest_triage["created_at"]

        return {
            "consultation_count": consultation_count,
            "chat_sessions_count": chat_sessions_count,
            "triage_count": triage_count,
            "reports_count": reports_count,
            "medical_records_count": len(medical_history) + triage_count,
            "last_visit": last_visit,
            "profile": profile,
        }

    # ── ASHA Community Operations (tenant-scoped by asha_id) ────────

    @staticmethod
    def _build_owner_query(patient_id_or_user_id: str, asha_id: str, is_admin: bool) -> Dict[str, Any]:
        candidates: List[Dict[str, Any]] = [{"user_id": patient_id_or_user_id}]
        if ObjectId.is_valid(patient_id_or_user_id):
            candidates.append({"_id": ObjectId(patient_id_or_user_id)})
        query: Dict[str, Any] = {"$or": candidates}
        if not is_admin:
            query["asha_id"] = asha_id
        return query

    async def get_community_patients(
        self, asha_id: str, limit: int = 50, is_admin: bool = False
    ) -> List[Dict[str, Any]]:
        collection = await self._get_collection()
        query = {} if is_admin else {"asha_id": asha_id}
        cursor = collection.find(query).sort("updated_at", -1).limit(limit)
        patients = []
        async for doc in cursor:
            doc_id = str(doc.pop("_id", ""))
            revealed = reveal_profile(doc)
            revealed["id"] = doc_id
            revealed["medical_records_count"] = len(doc.get("medical_history", []))
            revealed["consultation_count"] = len(doc.get("chat_history", []))
            revealed["risk_level"] = doc.get("risk_level", "NORMAL")
            revealed["village"] = doc.get("village", doc.get("location") or "Primary Ward")
            patients.append(revealed)
        return patients

    async def get_community_analytics(self, asha_id: str, is_admin: bool = False) -> Dict[str, Any]:
        patients = await self.get_community_patients(asha_id=asha_id, limit=500, is_admin=is_admin)
        total = len(patients)
        emergency_count = sum(1 for p in patients if p.get("risk_level") == "EMERGENCY")
        urgent_count = sum(1 for p in patients if p.get("risk_level") == "URGENT")
        normal_count = sum(1 for p in patients if p.get("risk_level", "NORMAL") == "NORMAL")
        maternal_count = sum(
            1 for p in patients
            if p.get("pregnancy_status")
            or (p.get("primary_condition") or "").lower().find("antenatal") >= 0
            or (p.get("primary_condition") or "").lower().find("maternal") >= 0
        )
        total_visits = sum(len(p.get("home_visits") or []) for p in patients)

        by_village: Dict[str, int] = {}
        for p in patients:
            v = p.get("village") or "Unassigned"
            by_village[v] = by_village.get(v, 0) + 1

        alerts = [
            {
                "id": p["id"],
                "name": p.get("name", "Resident"),
                "village": p.get("village", "Primary Ward"),
                "risk_level": p.get("risk_level"),
                "primary_condition": p.get("primary_condition", ""),
            }
            for p in patients
            if p.get("risk_level") in ("EMERGENCY", "URGENT")
        ][:10]

        return {
            "total_patients": total,
            "emergency_count": emergency_count,
            "urgent_count": urgent_count,
            "normal_count": normal_count,
            "maternal_count": maternal_count,
            "total_home_visits": total_visits,
            "by_village": by_village,
            "active_alerts": alerts,
        }

    async def register_community_patient(self, asha_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        collection = await self._get_collection()
        user_id = f"villager_{uuid.uuid4().hex[:8]}"
        now = datetime.now(timezone.utc)
        patient_doc = {
            "user_id": user_id,
            "asha_id": asha_id,
            "name": data.get("name", "Village Patient"),
            "age": data.get("age"),
            "gender": data.get("gender"),
            "phone": data.get("phone"),
            "location": data.get("village", "Local Village"),
            "village": data.get("village", "Local Village"),
            "primary_condition": data.get("primary_condition", "Routine Health Check"),
            "risk_level": data.get("risk_level", "NORMAL"),
            "language": data.get("language", "gu"),
            "medical_history": [],
            "home_visits": [],
            "created_at": now,
            "updated_at": now,
        }
        stored = protect_profile(patient_doc)
        result = await collection.insert_one(stored)
        patient_doc["id"] = str(result.inserted_id)
        return patient_doc

    async def update_community_patient(
        self,
        patient_id_or_user_id: str,
        updates: Dict[str, Any],
        asha_id: str,
        is_admin: bool = False,
    ) -> Optional[Dict[str, Any]]:
        collection = await self._get_collection()
        query = self._build_owner_query(patient_id_or_user_id, asha_id, is_admin)

        allowed_fields = ["risk_level", "primary_condition", "village", "notes", "age", "phone", "vitals"]
        set_data = {k: v for k, v in updates.items() if k in allowed_fields}
        # Always encrypt PHI fields before persistence!
        set_data = protect_profile(set_data)
        set_data["updated_at"] = datetime.now(timezone.utc)

        res = await collection.update_one(query, {"$set": set_data})
        if res.matched_count == 0:
            return None
        doc = await collection.find_one(query)
        if doc:
            doc_id = str(doc.pop("_id", ""))
            revealed = reveal_profile(doc)
            revealed["id"] = doc_id
            return revealed
        return None

    async def delete_community_patient(
        self,
        patient_id_or_user_id: str,
        asha_id: str,
        is_admin: bool = False,
    ) -> bool:
        collection = await self._get_collection()
        query = self._build_owner_query(patient_id_or_user_id, asha_id, is_admin)
        res = await collection.delete_one(query)
        return res.deleted_count > 0

    async def record_community_visit(
        self,
        patient_id_or_user_id: str,
        visit_data: Dict[str, Any],
        asha_id: str,
        is_admin: bool = False,
    ) -> Optional[Dict[str, Any]]:
        collection = await self._get_collection()
        query = self._build_owner_query(patient_id_or_user_id, asha_id, is_admin)

        visit_entry = {
            "date": datetime.now(timezone.utc).isoformat(),
            "bp": visit_data.get("bp"),
            "blood_sugar": visit_data.get("blood_sugar"),
            "temperature": visit_data.get("temperature"),
            "weight": visit_data.get("weight"),
            "hemoglobin": visit_data.get("hemoglobin"),
            "notes": visit_data.get("notes", ""),
            "action_taken": visit_data.get("action_taken", "Monitored vitals"),
            "follow_up_date": visit_data.get("follow_up_date"),
        }

        update_set: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc)}
        if visit_data.get("risk_level"):
            update_set["risk_level"] = visit_data["risk_level"]

        res = await collection.update_one(
            query,
            {"$push": {"home_visits": visit_entry}, "$set": update_set},
        )
        if res.matched_count == 0:
            return None
        return visit_entry


patient_service = PatientService()
