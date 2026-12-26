# HealthMitra 2.0 — AI-Powered Multilingual Healthcare Platform for India

<div align="center">

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI%200.104-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React 19](https://img.shields.io/badge/Frontend-React%2019%20%7C%20TypeScript-61DAFB?logo=react&logoColor=black)](https://react.dev)
[![AI Engine](https://img.shields.io/badge/AI%20Engine-Groq%20%2B%20Safety%20Rules-F55036?logo=meta&logoColor=white)](https://groq.com)
[![Database](https://img.shields.io/badge/Database-MongoDB%202dsphere-47A248?logo=mongodb&logoColor=white)](https://www.mongodb.com)
[![Languages](https://img.shields.io/badge/Languages-EN%20%7C%20HI%20%7C%20GU%20%7C%20TA%20%7C%20MR-0EA5E9)](#core-features--modules)
[![Security](https://img.shields.io/badge/Security-Fernet%20%2B%20bcrypt%20%2B%20JWT-DC2626)](#security--privacy-architecture)
[![Tests](https://img.shields.io/badge/Tests-43%20Backend%20%7C%2027%20Frontend-16A34A)](#testing--quality-assurance)

**Consolidated, modernized, and hardened healthcare assistance platform for India — uniting multilingual AI symptom triage, medical report explanations, geospatial hospital discovery, medicine safety guidance, government health schemes, and tenant-isolated ASHA worker field operations.**

[Visual Showcase](#-platform-facilities--visual-showcase) • [Architecture](#️-system-architecture) • [What's New in 3.0](#-whats-new-in-healthmitra-30) • [Quickstart](#-getting-started) • [API Reference](#-api-reference) • [Deployment](DEPLOYMENT_GUIDE.md) • [Audit](PROJECT_AUDIT.md)

</div>

<div align="center">

<img src="docs/screenshots/01_landing_page.png" alt="HealthMitra Platform Overview" width="100%" />

</div>

---

## Table of Contents

- [Problem Statement](#-problem-statement)
- [What's New in HealthMitra 3.0](#-whats-new-in-healthmitra-30)
- [Platform Facilities & Visual Showcase](#-platform-facilities--visual-showcase)
- [System Architecture](#️-system-architecture)
- [AI & Safety-First Clinical Pipeline](#-ai--safety-first-clinical-pipeline)
- [Core Features & Modules](#-core-features--modules)
- [ASHA Community Health Portal](#-asha-community-health-portal)
- [Technology Stack](#️-technology-stack)
- [Security & Privacy Architecture](#-security--privacy-architecture)
- [Getting Started](#-getting-started)
- [Local Demo Accounts](#-local-demo-accounts)
- [API Reference](#-api-reference)
- [Testing & Quality Assurance](#-testing--quality-assurance)
- [Documentation Index](#-documentation-index)
- [Ethical AI & Medical Disclaimer](#️-ethical-ai--medical-disclaimer)

---

## Problem Statement

Over **65% of India's population** lives in rural and semi-urban communities, yet most specialist doctors and diagnostics remain concentrated in urban metros. This creates four core barriers:

1. **Language & Literacy Barriers**: Citizens often struggle to describe symptoms or interpret complex English diagnostic reports.
2. **Delayed Emergency Recognition**: Warning signs of cardiac events, stroke, severe bleeding, or snake bites can go unrecognized without immediate triage guidance.
3. **Fragmented Facility Discovery**: Locating nearby hospitals, PHCs/CHCs, clinics, or pharmacies with contact details and directions remains difficult.
4. **Manual Frontline Workflows**: ASHA workers manage large village cohorts with paper registers, making longitudinal vitals tracking and referrals hard to coordinate.

---

## What's New in HealthMitra 3.0

HealthMitra 3.0 was built by auditing and consolidating **`Yatharth7651/Healthmitra`** (original) and **`Jaydeep0832/healthmitra`** (upgraded). See [REPOSITORY_COMPARISON.md](REPOSITORY_COMPARISON.md) and [PROJECT_AUDIT.md](PROJECT_AUDIT.md) for the complete 20-point comparison and bug-fix log.

- **Restored Medicine Information & Interaction Guide** (`/medicines`, `/api/v1/medicines/*`) with safety precautions, warnings, and consultation guidance (no unsafe prescriptions or dosages).
- **Persistent, Encrypted History**: Restored owner-scoped MongoDB history for **Symptom Triage** (`triage_records`) and **Medical Reports** (`reports`) with Fernet encryption at rest.
- **Full 5-Language Parity (`en`, `hi`, `gu`, `ta`, `mr`)**: Added **Tamil** and **Marathi** across backend triage, emergency keywords, chatbot fallbacks, report summaries, and Unicode detection — eliminating Gujarati leakage into other languages.
- **Pan-India Hospital Coverage**: Merged 8 major metro hospitals (Delhi, Mumbai, Bangalore, Chennai, Varanasi, Hyderabad) alongside 170 Gujarat facilities (**177 valid seeded records**) plus city/keyword search (`/api/v1/hospitals/search?q=...`).
- **Security Hardening**: Fixed missing `HTTPException` import (`patients.py`), enforced strict **`asha_id` tenant isolation** (IDOR fix), encrypted `phone` on PATCH, removed hardcoded `ASHA2026` passcode leak, added Bearer auth on `/api/v1/schemes/claims`, added `POST /api/v1/auth/refresh`, server-side JWT revocation on logout, and strict CORS.
- **Lab Report Accuracy & Anti-Hallucination**: Fixed HbA1c (`≥5.7%`) and FBS (`≥100 mg/dL`) prediabetes boundaries and added `_filter_grounded_biomarkers()` so the LLM cannot invent values absent from the report text.
- **Env-Driven Deployment**: Removed hardcoded Render URLs from `api.ts` and `frontend/Dockerfile`, pinned `httpx>=0.25.0,<0.28.0`, and fixed `.gitignore` to exclude `.venv/` and `.pytest_cache/`.

---

## Application Screenshots

> Captured directly from the live running HealthMitra 3.0 application (`http://localhost:3000`, `1440×900` headless Chrome) using synthetic demo accounts and synthetic laboratory values only — zero mockups, zero real patient data, and zero console errors.

### Home Page and Authentication

![HealthMitra Home Page](docs/screenshots/01-homepage.png)
*Landing page featuring the emergency helpline banner (108 / 112), multilingual navigation, SOS trigger, and feature overview across symptom triage, AI chat, lab reports, hospitals, medicines, schemes, and dashboards.*

![HealthMitra Login Page](docs/screenshots/02-login.png)
*Secure sign-in portal authenticating patients and ASHA workers via bcrypt password hashing and revocable JWT bearer tokens.*

![HealthMitra Registration Page](docs/screenshots/03-register.png)
*Dual-role registration supporting standard patient signup and passcode-gated ASHA community worker onboarding.*

### User Dashboard

![HealthMitra User Dashboard](docs/screenshots/04-dashboard.png)
*Patient dashboard displaying encrypted profile details (including emergency contact and blood group), live counts for consultations, symptom checks, and lab reports, plus saved medical history.*

### AI Symptom Checker

![Symptom Checker Interface](docs/screenshots/05-symptom-checker.png)
*Natural-language and voice-enabled symptom intake with language selector (`en`, `hi`, `gu`, `ta`, `mr`), age, gender, and duration context.*

![Symptom Checker Triage Results](docs/screenshots/06-triage-results.png)
*4-tier urgency classification (`EMERGENCY`, `URGENT`, `ROUTINE`, `SELF_CARE`) backed by deterministic pre-/post-LLM emergency safety overrides, recommended actions, warning signs, and doctor disclaimer.*

### Medical Report Analysis

![Medical Report Upload Interface](docs/screenshots/07-report-upload.png)
*Validated PDF/image upload dropzone enforcing MIME type, `%PDF` magic-byte checks, 10 MB size limit, and decompression-bomb protection.*

![Medical Report Analysis Results](docs/screenshots/08-medical-report-analysis.png)
*Patient-friendly evaluation header with calm out-of-range follow-up classification and plain-language summary.*

![Biomarker Extraction Table](docs/screenshots/09-biomarker-results.png)
*All 13 biomarkers extracted from the synthetic CBC, Glucose, Lipid & Renal panel (including Hemoglobin, Hematocrit, MCV, MCH, WBC, Platelets, RBC, FBS, Total Cholesterol, LDL, HDL, Triglycerides, and Creatinine) with preserved report reference ranges (`LAB RANGE` badge).*

![Clinical Summary and Recommendations](docs/screenshots/10-clinical-summary.png)
*Key clinical observations, questions to ask a doctor, lifestyle recommendations, and mandatory educational disclaimer.*

### Hospital Finder

![Hospital Finder and Map](docs/screenshots/11-hospital-finder.png)
*Interactive Leaflet map powered by MongoDB `2dsphere` geospatial queries across 177 curated reference facilities (Gujarat + pan-India metros) with distance sorting, filters, and directions.*

### Medicine Information

![Medicine Information Page](docs/screenshots/12-medicine-information.png)
*Safety-first OTC and prescription medicine reference featuring precautions, warnings, consultation guidance, and a basic drug interaction checker without unsafe dosage prescribing.*

### ASHA Worker Dashboard

![ASHA Worker Dashboard](docs/screenshots/13-asha-dashboard.png)
*Tenant-isolated frontline portal (`asha_id` scoped) showing village resident registry, urgent/maternal alerts, home-visit vitals logging, NHM referral slip generator, and CSV export.*

### Multilingual Support

![Gujarati Interface](docs/screenshots/14-gujarati-interface.png)
*Live Gujarati (`ગુજરાતી`) localization demonstrating translated navigation, headings, filters, and scheme cards (full backend and frontend parity across English, Hindi, Gujarati, Tamil, and Marathi).*

---

## Platform Facilities & Visual Showcase

> **Note**: Screenshots below showcase the HealthMitra interface layout from the shared UI baseline (`docs/screenshots/`). Version 3.0 additionally introduces the **Medicines & Interaction Guide** (`/medicines`), **Tamil & Marathi** backend parity, **persistent encrypted Triage & Report History** on the Dashboard, and **tenant-scoped ASHA analytics**.

### 1. ASHA Community Health Worker Field Portal
> **Frontline operational dashboard** for registering village residents, flagging urgent/emergency risks, logging home-visit vitals, generating printable NHM referral slips, and exporting monthly CSV rosters — strictly isolated per ASHA worker (`asha_id`).

<p align="center">
  <img src="docs/screenshots/03_asha_worker_dashboard.png" alt="ASHA Worker Community Portal Dashboard" width="100%" />
</p>

---

### 2. Geospatial Medical Facilities & Healthcare Locator
> **Interactive Leaflet map & `2dsphere` discovery engine** indexing **177 curated reference facilities** across Gujarat and major Indian metros, with optional live **OpenStreetMap Overpass** sync, distance sorting, filters, and GPS directions.

<p align="center">
  <img src="docs/screenshots/04_hospital_facilities.png" alt="Geospatial Healthcare Locator & Facilities" width="100%" />
</p>

---

### 3. Multilingual AI Symptom Triage & Red-Flag Checker
> **4-tier urgency classification** (`EMERGENCY`, `URGENT`, `ROUTINE`, `SELF_CARE`) with voice input (Web Speech API), pre- and post-LLM deterministic emergency safety overrides, and 5-language support (**English, Hindi, Gujarati, Tamil, Marathi**).

<p align="center">
  <img src="docs/screenshots/05_symptom_triage.png" alt="Multilingual AI Symptom Triage" width="100%" />
</p>

---

### 4. Government Health Schemes & Patient Benefits Directory
> **Central & State scheme explorer** covering Ayushman Bharat PM-JAY, MA Yojana, Vay Vandana (70+), Chiranjeevi, Bal Sakha, KPSY, MJPJAY, and Jan Aushadhi — with smart eligibility checker, affordable insurance guide, and authenticated claims tracker.

<p align="center">
  <img src="docs/screenshots/06_government_schemes.png" alt="Government Health Schemes Directory" width="100%" />
</p>

---

### 5. Medical Report & Lab Value Analyzer
> Supports **PDF (`PyMuPDF`)**, **image/scanned-PDF OCR (`Tesseract`)**, and **direct text paste** with MIME/size/magic-byte validation, adult reference range comparisons, anti-hallucination value grounding, and encrypted history storage.

<p align="center">
  <img src="docs/screenshots/07_lab_reports_analyzer.png" alt="AI Diagnostic Lab Report Analyzer" width="100%" />
</p>

---

### 6. Patient Health Record & Wellness Dashboard
> **Personalized longitudinal portal** showing real counts across consultations, symptom checks, lab reports, medical history, recent chats, and encrypted profile fields (including **emergency contact** and **blood group**).

<p align="center">
  <img src="docs/screenshots/03_patient_dashboard.png" alt="Patient Health Dashboard" width="100%" />
</p>

---

### 7. Instant Emergency SOS Response Modal
> **One-click emergency modal** accessible from every page with quick-dial links (**108** Ambulance, **112** National Emergency, **104** Health Advice, **1091** Women's Helpline) and immediate first-aid steps.

<p align="center">
  <img src="docs/screenshots/09_emergency_sos.png" alt="Emergency Medical SOS System" width="100%" />
</p>

---

### 8. 24/7 Multilingual Clinical AI Assistant
> **Viewport-fixed conversational assistant** with isolated per-user multi-session history, structured numbered guidance, Groq model cascade with HTTP `429` retry/backoff, and deterministic 5-language clinical fallback when offline.

<p align="center">
  <img src="docs/screenshots/08_ai_chatbot.png" alt="HealthMitra Multilingual AI Assistant" width="100%" />
</p>

---

### 9. Dual-Role Authentication & Onboarding (Login & Sign Up)
> **bcrypt + JWT authentication** supporting Patients and passcode-gated ASHA Workers, with server-side token revocation on logout/refresh and rate limiting on auth endpoints.

| Secure Login Portal | Dual-Role Registration |
| :---: | :---: |
| <img src="docs/screenshots/02_onboarding_login.png" alt="HealthMitra Login Portal" width="100%" /> | <img src="docs/screenshots/02_onboarding_register.png" alt="HealthMitra Dual-Role Registration" width="100%" /> |

---

## System Architecture

```mermaid
flowchart TB
    subgraph Clients["Presentation Layer (React 19 + TypeScript)"]
        Patient["Patient Web / Mobile UI"]
        Asha["ASHA Worker Field Portal"]
    end

    subgraph Gateway["Reverse Proxy / Hosting"]
        Proxy["Nginx / Vercel SPA Hosting"]
    end

    subgraph Backend["Application Layer (FastAPI /api/v1)"]
        Auth["Auth & RBAC\n(bcrypt + JWT + Revocation TTL)"]
        Triage["Symptom Triage Engine\n(Pre/Post Safety Rules + History)"]
        Chat["Modular Chat Engine\n(Groq Cascade + 5-Lang Fallback)"]
        Reports["Lab Report Analyzer\n(PyMuPDF + OCR + Grounding)"]
        Meds["Medicine Reference API\n(Safety & Interactions)"]
        Hosp["Hospital Locator\n(2dsphere + OSM Sync)"]
        Schemes["Health Schemes & Claims"]
        Patients["Patient & ASHA Service\n(Fernet PHI + asha_id Isolation)"]
    end

    subgraph External["Optional External Services"]
        Groq["Groq Cloud API\n(Env-configured Models)"]
        OSM["OpenStreetMap Overpass API"]
    end

    subgraph Storage["Persistence"]
        Mongo[("MongoDB / Atlas\n• 2dsphere Hospitals (177 seeded)\n• Encrypted PHI Collections\n• TTL Revoked Tokens & Audit Logs")]
    end

    Patient --> Proxy
    Asha --> Proxy
    Proxy --> Backend
    Triage --> Groq
    Chat --> Groq
    Reports --> Groq
    Hosp -.-> OSM
    Auth --> Mongo
    Triage --> Mongo
    Chat --> Mongo
    Reports --> Mongo
    Hosp --> Mongo
    Patients --> Mongo
```

---

## AI & Safety-First Clinical Pipeline

HealthMitra combines **deterministic safety rules** with optional **Groq AI** explanations:

1. **Pre-LLM Emergency Bypass**: Checks red-flag symptoms (chest pain, breathing difficulty, stroke signs, heavy bleeding, unconsciousness, snake bite, poisoning, severe burns, seizures) across **English, Hindi, Gujarati, Marathi, and Tamil** — escalating immediately to `EMERGENCY` + **108 / 112**.
2. **Env-Configurable Groq Model Cascade**: Uses `GROQ_MODEL` (default `llama-3.3-70b-versatile`) with `GROQ_FALLBACK_MODELS` (`llama-3.1-8b-instant`), strict timeouts, and HTTP `429` retry/backoff.
3. **Post-LLM Safety Verification**: Ensures an AI response can never downgrade a deterministic emergency red flag.
4. **Guaranteed Offline Fallback**: When `GROQ_API_KEY` is unset or unreachable, deterministic 5-language clinical fallback responses are served transparently with `fallback_used: true`.
5. **Report Value Grounding**: Filters out any LLM-returned biomarker whose numeric value does not explicitly appear in the uploaded document — preventing invented medical values.

---

## Core Features & Modules

### 4-Tier Clinical Urgency Classification

| Urgency Tier | Example Indicators | Recommended Action |
| :--- | :--- | :--- |
| **EMERGENCY** | Chest pain, difficulty breathing, stroke signs, heavy bleeding, snake bite, poisoning | **Immediate**: Dial **108 / 112** and go to the nearest ER |
| **URGENT** | Persistent high fever (≥103°F), acute abdominal pain, blood in stool/vomit, dehydration | **Within 12–24 hrs**: Same-day CHC / District Hospital evaluation |
| **ROUTINE** | Persistent fatigue, chronic discomfort, recurring symptoms needing tests | **Scheduled OPD**: Book consultation with a General Physician |
| **SELF_CARE** | Mild cold, runny nose, mild headache, occasional acidity | **Home Monitoring**: Rest, hydration, see a doctor if >2–3 days |

### Life-Saving Emergency First-Aid Protocols (Available in SOS Modal)

| Condition | Immediate Action |
| :--- | :--- |
| **Cardiac Arrest** | Start adult CPR (30 compressions : 2 rescue breaths at 100–120/min) and call **108** |
| **Suspected Heart Attack** | Keep patient calm and seated comfortably, loosen tight clothing, call **108** immediately |
| **Severe Bleeding** | Apply firm direct pressure with clean cloth/gauze, elevate if safe, call **108** |
| **Stroke** | Check **F.A.S.T.** (Face drooping, Arm weakness, Speech slurred, Time to call **108**) |

### Lab Report Biomarker Reference Ranges (Educational)

| Biomarker | Typical Adult Range | Out-of-Range Flag |
| :--- | :--- | :--- |
| **Hemoglobin (Hb)** | `12.0 – 16.0 g/dL` | `< 12.0` LOW · `> 16.0` HIGH |
| **Platelet Count** | `150,000 – 450,000 /µL` | `< 150k` LOW · `> 450k` HIGH |
| **Fasting Blood Sugar (FBS)** | `70 – 99 mg/dL` | `≥ 100` HIGH (100–125 borderline/prediabetes) |
| **HbA1c** | `< 5.7%` | `≥ 5.7%` HIGH (5.7–6.4% prediabetes range) |
| **Serum Creatinine** | `0.7 – 1.3 mg/dL` | `< 0.7` LOW · `> 1.3` HIGH |
| **Total Cholesterol** | `< 200 mg/dL` | `≥ 200` HIGH |

### Key Government Health Schemes Directory

| Scheme | Authority | Coverage | Target Beneficiaries |
| :--- | :--- | :--- | :--- |
| **Ayushman Bharat (PM-JAY)** | National Health Authority | **₹5 Lakh / family / yr** | Vulnerable & SECC 2011 / priority cardholders |
| **Ayushman Vay Vandana** | MoHFW | **₹5 Lakh / senior / yr** | Universal for citizens aged **70+** |
| **Mukhyamantri Amrutam (MA)** | Govt. of Gujarat | **Up to ₹10 Lakh / family / yr** | BPL & lower-middle-class families (≤ ₹4 Lakh/yr) |
| **MJPJAY** | Govt. of Maharashtra | **₹5 Lakh / family / yr** | Maharashtra ration cardholders |
| **Jan Aushadhi (PMBJP)** | PMBI | **50–90% savings** | Universal access to generic medicines |

---

## ASHA Community Health Portal

- **Passcode-Gated Enrollment**: Set `ASHA_REGISTRATION_PASSCODE` in `backend/.env` (disabled safely when unset; never leaked in API error messages).
- **Strict Tenant Isolation**: Every ASHA worker can only view, update, log visits for, or discharge residents assigned to their own `asha_id` (`admin` role has global view).
- **Community Analytics Endpoint**: `GET /api/v1/patients/community/analytics` returns real-time totals, urgent/emergency counts, maternal/ANC cohort size, ward breakdown, and active alerts.
- **Home Visit Vitals & NHM Referral Slips**: Record BP, glucose, temperature, weight, Hb, follow-up dates, print PHC/CHC referral slips, and export monthly CSV rosters.

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React `19.2`, TypeScript, TailwindCSS `3.3`, Zustand `4.5`, React Router `7`, Axios, Leaflet / React-Leaflet, Lucide Icons, Framer Motion |
| **Backend** | FastAPI `0.104`, Uvicorn, Pydantic v2, Pydantic Settings, Motor `3.3` / PyMongo `4.6`, `httpx`, `groq`, `PyMuPDF`, `Pillow`, `pytesseract`, `langdetect` |
| **Security** | `passlib[bcrypt]`, `python-jose` JWT (`jti` + MongoDB TTL revocation), **Fernet** field-level encryption (`cryptography`, AES-128-CBC + HMAC-SHA256), rate limiting, audit middleware |
| **Database** | MongoDB (local or Atlas with `certifi` TLS) — `2dsphere` geospatial index, unique email index, TTL revocation index |
| **DevOps** | Docker Compose, Nginx, Render (`render.yaml`), Vercel (`vercel.json`), GitHub Actions CI |

---

## Security & Privacy Architecture

- **Password Hashing**: `bcrypt` via `passlib` (plaintext passwords never stored).
- **Field-Level PHI Encryption**: Sensitive fields (`name`, `phone`, `emergency_contact`, `emergency_contact_name`, `symptoms`, `explanation`, `extracted_text`, `patient_summary`, chat messages) are encrypted with **Fernet (AES-128-CBC + HMAC-SHA256)** and stored with an `enc:` prefix.
- **Stateful JWT Revocation**: Logout and `/api/v1/auth/refresh` immediately revoke the old token in MongoDB's TTL-indexed `revoked_tokens` collection.
- **RBAC & Ownership Checks**: Protected routes enforce Bearer auth, `require_role("asha_worker"|"admin")`, owner-scoped history (`user_id`), and tenant-scoped community records (`asha_id`).
- **Safe File Uploads**: Strict MIME + `%PDF` magic-byte checks, `10 MB` cap, `Image.MAX_IMAGE_PIXELS = 20_000_000` bomb protection, and in-memory parsing.
- **Key Rotation Utility**: `backend/scripts/rotate_encryption_key.py`.

---

## Getting Started

### Prerequisites
- Python `3.11` or `3.12`
- Node.js `18+` or `20+` LTS
- MongoDB (local Community Server **or** MongoDB Atlas URI)
- Optional: **Tesseract OCR** (for image/scanned-PDF uploads; bundled inside `backend/Dockerfile`)
- Optional: **Groq Cloud API Key** from https://console.groq.com/

### Option A: Windows Local Setup (PowerShell)

**1. Backend**
```powershell
git clone https://github.com/Yatharth7651/Healthmitra_v2.git
cd Healthmitra_v2\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Generate security keys and add them to `backend\.env`:
```powershell
python -c "import secrets; print('SECRET_KEY=' + secrets.token_urlsafe(48))"
python -c "from cryptography.fernet import Fernet; print('ENCRYPTION_KEY=' + Fernet.generate_key().decode())"
```

Start the FastAPI backend:
```powershell
uvicorn app.main:app --reload --port 8000
```

**2. Frontend** *(new PowerShell terminal)*
```powershell
cd Healthmitra_v2\frontend
npm install --legacy-peer-deps
Copy-Item .env.example .env
npm start
```

Open:
- **Web App**: http://localhost:3000
- **Swagger API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/health

### Option B: Docker Compose

```bash
cp backend/.env.example backend/.env
# Add SECRET_KEY, ENCRYPTION_KEY, MONGODB_URI (or mongo service), optional GROQ_API_KEY
docker compose up -d --build
docker compose ps
```

---

## Local Demo Accounts

For local testing and demonstrations, run the idempotent seeder inside `backend/`:

```powershell
.\.venv\Scripts\python.exe scripts\seed_demo_accounts.py
```

| Role | Email | Password | Seeded Local Data |
| :--- | :--- | :--- | :--- |
| **Patient** | `patient@healthmitra.com` | `Patient@2026` | Profile (`B+`, emergency contact), 2 triage checks, 2 lab reports, 1 chat session |
| **ASHA Worker** | `asha@healthmitra.com` | `AshaWorker@2026` | `ASHA-GJ-0412`, 4 assigned village residents with logged home visits |

> *Do not use demo credentials in public production deployments.*

---

## API Reference

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Public | DB connectivity, AI config boolean, OCR availability, languages |
| `POST` | `/api/v1/auth/register` | Public | Register Patient or passcode-gated ASHA Worker |
| `POST` | `/api/v1/auth/login` | Public | Authenticate (JSON or form) and receive Bearer JWT |
| `POST` | `/api/v1/auth/refresh` | Bearer | Rotate JWT and revoke previous token |
| `POST` | `/api/v1/auth/logout` | Bearer | Revoke JWT in MongoDB TTL blacklist |
| `GET` | `/api/v1/auth/me` | Bearer | Authenticated user metadata |
| `POST` | `/api/v1/triage/check` | Bearer | Symptom triage with pre/post safety rules & history persistence |
| `GET` | `/api/v1/triage/history` | Bearer | Saved symptom assessments (owner-scoped) |
| `DELETE` | `/api/v1/triage/{id}` | Bearer | Delete own triage record |
| `POST` | `/api/v1/chatbot/message` | Bearer | Multilingual AI chat turn |
| `POST` | `/api/v1/chatbot/session/new` | Bearer | Start a new isolated chat session |
| `GET` | `/api/v1/chatbot/sessions` | Bearer | List user's chat sessions |
| `GET/DELETE` | `/api/v1/chatbot/history` | Bearer | Retrieve or clear own chat history |
| `POST` | `/api/v1/reports/upload` | Bearer | Upload PDF/image report for extraction & summary |
| `POST` | `/api/v1/reports/analyze-text` | Bearer | Analyze pasted lab report values |
| `GET` | `/api/v1/reports/history` | Bearer | Saved report summaries (owner-scoped) |
| `GET/DELETE` | `/api/v1/reports/{id}` | Bearer | View or delete own report |
| `GET` | `/api/v1/medicines` | Public | Search medicine safety reference |
| `GET` | `/api/v1/medicines/info/{name}` | Public | Lookup by generic or brand example |
| `GET` | `/api/v1/medicines/interactions` | Public | Check reference interaction note |
| `GET` | `/api/v1/hospitals/nearby` | Public | MongoDB `2dsphere` nearby facility query |
| `GET` | `/api/v1/hospitals/search` | Public | Search by city/name (`q`) or `service` |
| `GET` | `/api/v1/patients/me/dashboard` | Bearer | Unified patient dashboard metrics |
| `PUT` | `/api/v1/patients/me` | Bearer | Update encrypted profile & emergency contact |
| `GET` | `/api/v1/patients/community` | ASHA/Admin | Tenant-scoped villager roster |
| `GET` | `/api/v1/patients/community/analytics` | ASHA/Admin | Community risk, maternal & visit analytics |
| `POST` | `/api/v1/patients/community/register` | ASHA/Admin | Register villager under calling worker |
| `PATCH/DELETE` | `/api/v1/patients/community/{id}` | ASHA/Admin | Update or discharge own villager |
| `POST` | `/api/v1/patients/community/{id}/visit` | ASHA/Admin | Log home-visit vitals |
| `GET` | `/api/v1/schemes` | Public | Government health schemes directory |
| `POST` | `/api/v1/schemes/check-eligibility` | Public | Smart scheme eligibility matcher |
| `GET/POST` | `/api/v1/schemes/claims` | Bearer | Authenticated claims tracker |

---

## Testing & Quality Assurance

Verified directly against live MongoDB (`127.0.0.1:27017`) and running FastAPI (`:8000`) — see [TESTING_REPORT.md](TESTING_REPORT.md) for full details:

| Suite | Result |
| :--- | :--- |
| **Backend Live Suite** (`pytest tests\ -v`) | **43 / 43 PASSED** (`test_consolidated`, `test_integration`, `test_schemes`, `test_security`) |
| **Live MongoDB E2E Script** | **PASS** (177 facilities seeded, encryption `enc:` verified at rest, ASHA isolation 404 verified, token revocation verified) |
| **Frontend Jest Suite** (`npm test -- --watchAll=false`) | **5 / 5 suites, 27 / 27 PASSED** |
| **Frontend Production Build** (`npm run build`) | **PASS** (`main.719b3796.js`: **116.07 kB gzipped** + 12 lazy chunks) |

---

## Documentation Index

- [REPOSITORY_COMPARISON.md](REPOSITORY_COMPARISON.md) — Verified 20-point comparison of both original repositories
- [PROJECT_AUDIT.md](PROJECT_AUDIT.md) — Retained features, dead code removed, bugs fixed, and new features
- [TESTING_REPORT.md](TESTING_REPORT.md) — Automated and live verification results & limitations
- [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) — MongoDB Atlas, Groq, Render (Docker), Vercel, Docker Compose & troubleshooting

---

## Ethical AI & Medical Disclaimer

> **IMPORTANT MEDICAL NOTICE**: HealthMitra provides **preliminary educational healthcare information only**. It is **NOT** a medical device, confirmed clinical diagnosis tool, or prescription service. Always consult a licensed doctor or pharmacist before starting, stopping, or changing any medication or treatment.
>
> In any life-threatening emergency (chest pain, difficulty breathing, severe bleeding, stroke symptoms, unconsciousness, snake bite, poisoning), immediately call **108** (Ambulance), **102** (Maternal/Neonatal), or **112** (National Emergency).

---

<div align="center">
  <sub>Built for accessible, multilingual healthcare across India • HealthMitra 3.0</sub>
</div>
