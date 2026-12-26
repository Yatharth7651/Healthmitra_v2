# HealthMitra — Project Audit & Consolidation Summary

This audit documents every architectural decision, feature recovered from the original repository, bug fixed from both repositories, and newly added capability in `HealthMitra_Upgrade/final_healthmitra/`.

## 1. Original Repositories Inspected (Untouched)

- `HealthMitra_Upgrade/original_version/` ← `https://github.com/Yatharth7651/Healthmitra` (commit `ddc227c`)
- `HealthMitra_Upgrade/upgraded_version/` ← `https://github.com/Jaydeep0832/healthmitra` (commit `c3bf401`)

Neither cloned folder was modified during analysis or consolidation.

## 2. Features Retained From Each Repository

### Retained from `original_version` (`Yatharth7651/Healthmitra`)
- **Medicine Information & Drug Interaction Checker** — restored as active `/api/v1/medicines/*` router + brand-new `Medicines.tsx` UI page (safety-focused, NO unsafe prescriptions or individualized dosages).
- **Persistent Symptom Triage History (`triage_records`)** — restored with owner-scoped `GET /api/v1/triage/history` and `DELETE /api/v1/triage/{id}`, with Fernet PHI encryption.
- **Persistent Medical Report History (`reports`)** — restored with owner-scoped `GET /api/v1/reports/history`, `GET /api/v1/reports/{id}`, and `DELETE /api/v1/reports/{id}`, with Fernet PHI encryption.
- **Broad Symptom Rule Library** — merged emergency/urgent/self-care rules (snake bite, poisoning, severe burns, fractures, bleeding, persistent fever, etc.).
- **Pan-India Metro Hospital Coverage** — merged 8 major facilities across Delhi, Mumbai, Bangalore, Chennai, Varanasi, and Hyderabad into `hospitals_data.csv` (now 177 valid rows).
- **Extended Patient Profile Fields** — restored `emergency_contact`, `emergency_contact_name`, `allergies`, `known_diseases`, `current_medicines`, `blood_group`, `district`, `state`, and `pregnancy_status`.

### Retained from `upgraded_version` (`Jaydeep0832/healthmitra`)
- **FastAPI `/api/v1/*` architecture** with Pydantic Settings (`app/config.py`), `certifi` MongoDB Atlas TLS, and audit logging middleware.
- **Security Layer**: `bcrypt` password hashing, mandatory `SECRET_KEY` (≥32 chars) & Fernet `ENCRYPTION_KEY`, stateful JWT revocation (`revoked_tokens` MongoDB TTL index), RBAC (`require_role`), and rate limiting.
- **Modular Vernacular Chatbot** (`app/services/chat/*`) with isolated per-user multi-session storage.
- **React 19 + TypeScript + Zustand + TailwindCSS + Lucide** lazy-loaded frontend with `ErrorBoundary`, `AuthGuard`, and `EmergencyModal` (108/102/112/104).
- **Geospatial Hospital Locator** using MongoDB `2dsphere` `$geoNear` + idempotent CSV upsert + background OpenStreetMap Overpass sync + Leaflet map.
- **Government Health Schemes Portal** with eligibility checker, affordable insurance guide, and claim tracker.
- **ASHA Worker Community Field Portal** with resident roster, risk alerts, home visit vitals logging, NHM referral slip generator, and CSV export.
- **7-Locale i18n JSON Architecture** (`en, gu, hi, mr, bn, ta, te`) and locale formatters.
- **Deployment scaffolding**: `docker-compose.yml`, `docker-compose.prod.yml`, `render.yaml`, `vercel.json`, `nginx/` configs, and GitHub Actions workflows.

## 3. Removed Dead / Stub Code
- Removed unused legacy copies in `upgraded_version/backend/app/routes/`, `app/utils/`, and orphaned services (`admin_service.py`, `auth_service.py`, `database.py`, `report_service.py`, `triage_service.py`, `user_service.py`, `medicine_service.py`).
- Removed unused `google-cloud-translate` dependency and fake mock `translate_to_english` / `translate_to_target` stubs from `translation_service.py`.
- Removed unused `boto3` dependency (S3 was never implemented in source code).

## 4. Critical Bugs & Security Flaws Fixed

| # | Source | Issue | Fix Applied |
|---|---|---|---|
| 1 | Upgraded | `patients.py` raised `HTTPException` without importing it (`NameError`) | Added `HTTPException` and `status` imports |
| 2 | Upgraded | `get_community_patients()` returned *all* patients across all ASHA workers | Scoped queries strictly by `asha_id` (unless caller is `admin`) |
| 3 | Upgraded | `update/delete/visit` community endpoints lacked ownership checks (IDOR) | Added `_build_owner_query(..., asha_id, is_admin)` returning 404 if unauthorized |
| 4 | Upgraded | `update_community_patient()` persisted `phone` in plaintext | Applied `protect_profile()` before `$set` |
| 5 | Upgraded | `auth.py` revealed hardcoded passcode `ASHA2026` in HTTP 400 error message | Removed hardcoded default, fail closed if unset, generic error message |
| 6 | Upgraded | `schemes.py` `GET/POST /claims` had no authentication | Added `Depends(get_current_user)` |
| 7 | Upgraded | `scheme_service.py` KPSY Hindi title contained Gujarati text | Corrected to proper Hindi (`कस्तूरबा पोषण सहाय योजना (KPSY — गुजरात)`) |
| 8 | Upgraded | `triage.py` omitted Tamil (`ta`) & leaked Gujarati into `hi`/`mr`/`bn` | Full 5-language (`en, hi, gu, ta, mr`) + `bn` dictionary with zero cross-language leakage |
| 9 | Upgraded | `reports.py` HbA1c (`5.7`) & FBS (`100`) off-by-one boundary bug (`>` vs `>=`) | Updated to strict `high: 5.69` / `high: 99` so borderline/prediabetes values flag properly |
| 10 | Upgraded | LLM report output accepted without grounding check | Added `_filter_grounded_biomarkers()` to drop values not present in source text |
| 11 | Upgraded | `groq_client.py` hardcoded `qwen/qwen3.8-27b` with no `429` retry | Env-configurable `GROQ_MODEL` (`llama-3.3-70b-versatile`) + fallback list + `429` retry/backoff |
| 12 | Upgraded | `hospital_service.py` defined `_haversine` twice | Removed duplicate definition |
| 13 | Upgraded | Hardcoded `https://healthmitra-backend-mu58.onrender.com` in `api.ts` & `Dockerfile` | Made frontend API URL 100% env-driven (`REACT_APP_API_URL` or same-origin proxy) |
| 14 | Upgraded | No global 401 handler when JWT expires/revokes | Added `healthmitra:unauthorized` event listener logging user out cleanly |
| 15 | Upgraded | README mislabeled Fernet as AES-256-GCM | Accurately documented as **Fernet (AES-128-CBC + HMAC-SHA256)** |
| 16 | Original | SHA-256 password hash, hardcoded JWT secret, CORS `*` + credentials=True | Replaced with bcrypt, validated secrets, strict CORS origin handling |

## 5. Newly Added Features
- **Safety-First Medicines Page** (`frontend/src/pages/Medicines.tsx`) + `/api/v1/medicines/*` API.
- **ASHA Community Analytics Endpoint** (`GET /api/v1/patients/community/analytics`).
- **Token Refresh Endpoint** (`POST /api/v1/auth/refresh`) with old-token revocation.
- **Hospital Keyword/City Search** (`GET /api/v1/hospitals/search?q=...`).
- **Tamil (`ta`) & Marathi (`mr`) Full Backend Coverage** across triage, chatbot, emergency keywords, report summaries, and Unicode script detection.
- **Consolidated Automated Test Suite** (`backend/tests/test_consolidated.py`).
- **Live Health Check Diagnostics** (`/api/health` now reports MongoDB connectivity, AI config boolean without leaking keys, OCR binary availability, and supported languages).

## 6. Known Limitations
- **External AI API (`GROQ_API_KEY`)**: Not bundled in the repository. When unset or unreachable, deterministic multilingual safety rules and clinical fallbacks run automatically and honestly report `fallback_used` / `provider`.
- **Image / Scanned PDF OCR**: Requires the system `tesseract-ocr` binary (included in `backend/Dockerfile`). Text-based PDFs work via `PyMuPDF` without Tesseract.
- **Hospital Data**: The CSV seed contains **curated demonstration/reference entries** (177 facilities across Gujarat + 8 major pan-India metros). Live facility sync uses the public OpenStreetMap Overpass API when internet access is available.
- **Government Schemes Data**: Curated static dataset with official `.gov.in` links; not connected to a live NHA/PM-JAY TPA API.
- **Encryption Key Rotation**: Fernet protects sensitive fields at rest (`enc:` prefix). Store `ENCRYPTION_KEY` safely—losing it renders encrypted PHI unreadable.
- **Clinical Disclaimer**: HealthMitra provides preliminary educational health information only and is NOT a medical device, confirmed diagnosis tool, or prescription service.
