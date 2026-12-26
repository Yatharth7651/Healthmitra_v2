# HealthMitra 3.0 — Consolidated AI-Powered Healthcare Platform for India

HealthMitra 3.0 is a consolidated, modernized healthcare assistance platform built by analyzing, auditing, and merging the strongest features of two repositories:
- **Original**: `Yatharth7651/Healthmitra`
- **Upgraded**: `Jaydeep0832/healthmitra`

> **Medical Disclaimer**: HealthMitra provides **preliminary educational healthcare information only**. It is **NOT** a medical device, confirmed diagnosis tool, or prescription service. Always consult a qualified medical professional. In emergencies, immediately call **108** (Ambulance), **102** (Maternal/Neonatal), **112** (National Emergency), or **104** (Health Helpline).

---

## Key Features

- **AI Symptom Checker & Urgency Triage** (`/symptoms`):
  - Natural language + Web Speech voice input with age, gender, and duration context.
  - 4-tier urgency classification (`EMERGENCY`, `URGENT`, `ROUTINE`, `SELF_CARE`).
  - Deterministic **pre-LLM and post-LLM emergency safety overrides** across English, Hindi, Gujarati, Tamil, and Marathi.
  - Encrypted assessment history saved to MongoDB (`triage_records`) + optional nearby hospital lookup.
- **Multilingual AI Healthcare Chatbot** (`/chatbot`):
  - Isolated per-user multi-session conversations encrypted at rest.
  - Env-configurable Groq Cloud model cascade (`llama-3.3-70b-versatile` → `llama-3.1-8b-instant`) with HTTP `429` retry/backoff and deterministic 5-language fallbacks.
- **Medical Report Analyzer** (`/reports`):
  - PDF (`PyMuPDF`), image/scanned-PDF OCR (`Tesseract`), and direct text paste.
  - Strict MIME, magic-byte (`%PDF`), size (`10 MB`), and decompression-bomb checks.
  - Deterministic biomarker range comparison (fixed prediabetes boundaries for HbA1c ≥5.7% & FBS ≥100 mg/dL) + grounding filter preventing fabricated values.
  - Encrypted owner-scoped report history (`GET /api/v1/reports/history`).
- **Medicine Information & Interaction Guide** (`/medicines`):
  - Restored and modernized safety reference for common OTC and prescription medicines.
  - Safety precautions, warnings, basic interaction notes, and consultation guidance (no unsafe prescriptions or dosage advice).
- **Hospital Locator** (`/hospitals`):
  - MongoDB `2dsphere` geospatial queries + Haversine fallback + interactive Leaflet map.
  - 177 seeded reference facilities (Gujarat statewide + major pan-India metros: Delhi, Mumbai, Bangalore, Chennai, Varanasi, Hyderabad) + background OpenStreetMap Overpass sync.
  - Keyword/city search (`/api/v1/hospitals/search?q=...`) and distance sorting.
  - *Note*: Seeded CSV facilities are reference/demonstration data; OSM entries are live-synced when internet is available.
- **Patient Dashboard** (`/dashboard`):
  - Real counts across Consultations, Symptom Checks, Lab Reports, and Medical History.
  - Profile management with encrypted `phone`, `emergency_contact`, `blood_group`, and preferred language.
- **ASHA Worker Community Field Portal** (`/dashboard` for `asha_worker` role):
  - Tenant-scoped resident roster (`asha_id` isolation), risk alerts, home visit vitals logging, NHM referral slip modal, CSV export, and community analytics endpoint.
- **Government Health Schemes Portal** (`/schemes`):
  - Curated directory of Central & State schemes (PM-JAY, MA Yojana, Vay Vandana, Chiranjeevi, Bal Sakha, KPSY, MJPJAY, PMBJP), eligibility checker, and authenticated claim tracker.
- **Multilingual Support**:
  - Full UI + backend parity for **English (`en`)**, **Hindi (`hi`)**, **Gujarati (`gu`)**, **Tamil (`ta`)**, and **Marathi (`mr`)** (plus `bn`/`te` UI locale files).

---

## Architecture & Tech Stack

- **Backend**: FastAPI `0.104`, Python `3.11+`, Pydantic v2, Motor/PyMongo (`2dsphere` + TTL indexes), `bcrypt`/`passlib`, `python-jose` JWT + MongoDB revocation blacklist, **Fernet** field-level encryption (AES-128-CBC + HMAC-SHA256), `httpx`/`groq`, `PyMuPDF`, `Pillow`, `pytesseract`.
- **Frontend**: React `19`, TypeScript, TailwindCSS, Zustand, React Router (lazy-loaded), Axios, Leaflet / React-Leaflet, Lucide Icons, Framer Motion.
- **Database**: MongoDB (local or MongoDB Atlas with `certifi` TLS).
- **Proxy / Containers**: Docker Compose, Nginx, Render/Vercel configs.

---

## Windows Local Setup

### Prerequisites
- Python `3.11` or `3.12`
- Node.js `18+` or `20+` LTS
- MongoDB local server or MongoDB Atlas URI
- Optional: Tesseract OCR for image/scanned-PDF report analysis
- Optional: Groq Cloud API Key from https://console.groq.com/

### 1. Backend Setup (PowerShell)

```powershell
cd HealthMitra_Upgrade\final_healthmitra\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Generate security keys and add them to `backend\.env`:
```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Start the API server:
```powershell
uvicorn app.main:app --reload --port 8000
```
- API Docs (development): http://localhost:8000/docs
- Health Check: http://localhost:8000/api/health

### 2. Frontend Setup (PowerShell)

```powershell
cd HealthMitra_Upgrade\final_healthmitra\frontend
npm install --legacy-peer-deps
Copy-Item .env.example .env
npm start
```
- Web App: http://localhost:3000

---

## Key API Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/health` | Public | DB connectivity, AI config status, OCR availability |
| `POST` | `/api/v1/auth/register` | Public | Register patient or passcode-gated `asha_worker` |
| `POST` | `/api/v1/auth/login` | Public | Authenticate (JSON or form) and receive Bearer JWT |
| `POST` | `/api/v1/auth/refresh` | Bearer | Rotate JWT and revoke old token |
| `POST` | `/api/v1/auth/logout` | Bearer | Revoke JWT in MongoDB TTL blacklist |
| `GET` | `/api/v1/auth/me` | Bearer | Current user metadata |
| `POST` | `/api/v1/triage/check` | Bearer | Symptom triage with safety overrides & persistence |
| `GET` | `/api/v1/triage/history` | Bearer | Saved symptom assessments (owner-scoped) |
| `POST` | `/api/v1/chatbot/message` | Bearer | Multilingual AI chat turn |
| `GET` | `/api/v1/chatbot/sessions` | Bearer | List user's isolated chat sessions |
| `POST` | `/api/v1/reports/upload` | Bearer | Upload PDF/image report for extraction & summary |
| `POST` | `/api/v1/reports/analyze-text` | Bearer | Analyze pasted lab values |
| `GET` | `/api/v1/reports/history` | Bearer | Saved report summaries (owner-scoped) |
| `GET` | `/api/v1/medicines` | Public | Search medicine safety reference |
| `GET` | `/api/v1/medicines/interactions` | Public | Check reference interaction note |
| `GET` | `/api/v1/hospitals/nearby` | Public | `2dsphere` nearby hospital search |
| `GET` | `/api/v1/hospitals/search` | Public | City/name (`q`) or service search |
| `GET` | `/api/v1/patients/me/dashboard` | Bearer | Unified patient dashboard metrics |
| `PUT` | `/api/v1/patients/me` | Bearer | Update encrypted patient profile & emergency contact |
| `GET` | `/api/v1/patients/community` | ASHA/Admin | Tenant-scoped villager roster |
| `GET` | `/api/v1/patients/community/analytics` | ASHA/Admin | Community risk & visit analytics |
| `GET` | `/api/v1/schemes` | Public | Government health schemes directory |
| `POST` | `/api/v1/schemes/check-eligibility` | Public | Scheme eligibility matcher |
| `GET/POST` | `/api/v1/schemes/claims` | Bearer | Track user-submitted claims |

---

## Testing

```powershell
# Backend unit & regression suite
cd backend
.\.venv\Scripts\pytest.exe tests\test_consolidated.py -v

# Frontend unit tests
cd frontend
npm test -- --watchAll=false

# Frontend production build
npm run build
```

See [DEPLOYMENT_GUIDE.md](../DEPLOYMENT_GUIDE.md), [PROJECT_AUDIT.md](../PROJECT_AUDIT.md), [REPOSITORY_COMPARISON.md](../REPOSITORY_COMPARISON.md), and [TESTING_REPORT.md](../TESTING_REPORT.md) for full details.
