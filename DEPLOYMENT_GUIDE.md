# HealthMitra — Deployment Guide

This guide covers affordable, production-ready deployment options, environment variable setup, MongoDB Atlas configuration, HTTPS/CORS, file upload strategy, startup commands, and troubleshooting.

> **Pricing Disclaimer**: Cloud hosting providers frequently revise free-tier limits, sleep policies, and pricing. Always verify current plan terms before deploying—do not assume any platform offers a permanent, always-on free tier.

---

## 1. Recommended Architecture Options

| Stack Option | Frontend Host | Backend Host | Database | Trade-offs |
|---|---|---|---|---|
| **Option A (Low-Cost Cloud)** | **Vercel** (static React build) | **Render** Web Service (Docker or Python) | **MongoDB Atlas** (M0 shared cluster) | Easiest setup; free web services may sleep on idle (cold start ~30–60s). Note: OCR (`tesseract-ocr`) requires deploying the **Docker** runtime on Render rather than native Python buildpack. |
| **Option B (All-in-One PaaS)** | **Railway** | **Railway** (Docker) | **MongoDB Atlas** | Usage-based billing (credits/monthly tier), reliable persistent containers, supports Docker + Tesseract easily. |
| **Option C (Self-Hosted VPS)** | **Nginx** container | **FastAPI** container | **MongoDB Atlas** or local Mongo container | Full control via `docker-compose.prod.yml`, zero cold starts, predictable VPS cost, Certbot Let's Encrypt HTTPS. |

---

## 2. Database Setup — MongoDB Atlas

1. Create a cluster at https://cloud.mongodb.com/ (choose a region close to users, e.g., **Mumbai `ap-south-1`**).
2. Under **Database Access**, create a dedicated user with **Read and write to any database** (avoid reusing personal passwords).
3. Under **Network Access**, allow your backend host's egress IPs (or `0.0.0.0/0` only when required by dynamic PaaS egress, paired with a strong generated password).
4. Copy the connection string:
   ```text
   mongodb+srv://<username>:<password>@cluster0.xxxxx.mongodb.net/healthmitra?retryWrites=true&w=majority
   ```
5. `backend/app/db/mongodb.py` automatically loads `certifi.where()` for Atlas TLS verification.
6. On first startup, the backend automatically creates all required indexes (`2dsphere` on `hospitals.location`, TTL on `revoked_tokens.expires_at`, unique on `users.email`) and idempotently seeds `hospitals_data.csv` (177 facilities).

---

## 3. Generating Mandatory Security Keys

Run these locally with Python:

```powershell
# SECRET_KEY (JWT signing, min 32 chars)
python -c "import secrets; print(secrets.token_urlsafe(48))"

# ENCRYPTION_KEY (Fernet key for PHI fields at rest)
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

> **IMPORTANT**: Back up `ENCRYPTION_KEY` in a password manager. Rotating or losing it without running `backend/scripts/rotate_encryption_key.py` will prevent decryption of existing encrypted PHI records.

---

## 4. AI API Configuration (Groq Cloud)

1. Sign in to https://console.groq.com/ and create an API key.
2. Verify active model IDs in Groq docs: https://console.groq.com/docs/models
3. Set in backend environment variables (NEVER in frontend env vars!):
   ```env
   GROQ_API_KEY=gsk_your_real_key
   GROQ_MODEL=llama-3.3-70b-versatile
   GROQ_FALLBACK_MODELS=["llama-3.1-8b-instant"]
   GROQ_TIMEOUT_SECONDS=14
   ```
4. If `GROQ_API_KEY` is omitted or rate-limited, HealthMitra automatically falls back to its deterministic 5-language (`en`, `hi`, `gu`, `ta`, `mr`) clinical safety engine and marks responses with `fallback_used: true`.

---

## 5. Deploying Backend to Render (Docker Recommended for OCR)

1. Push `final_healthmitra/` to a **NEW** GitHub repository (never push to the original two repositories).
2. In Render Dashboard → **New Web Service** → connect your new repo.
3. Configure:
   - **Root Directory**: `backend`
   - **Runtime**: `Docker` (ensures `tesseract-ocr` is installed for image/scanned-PDF lab report analysis!)
   - **Health Check Path**: `/api/health`
4. Set Environment Variables:
   - `ENVIRONMENT=production`
   - `DOCS_ENABLED=false`
   - `SECRET_KEY=<generated>`
   - `ENCRYPTION_KEY=<generated>`
   - `ACCESS_TOKEN_EXPIRE_MINUTES=60`
   - `MONGODB_URI=mongodb+srv://...`
   - `MONGODB_DB_NAME=healthmitra`
   - `CORS_ORIGINS=["https://your-frontend.vercel.app"]`
   - `GROQ_API_KEY=gsk_...`
   - `GROQ_MODEL=llama-3.3-70b-versatile`
   - `GROQ_FALLBACK_MODELS=["llama-3.1-8b-instant"]`
   - `ASHA_REGISTRATION_PASSCODE=<strong_private_passcode>`
5. After deployment, verify:
   ```text
   https://<your-backend-url>/api/health
   ```
   Confirm `"status": "ok"`, `"database": "connected"`, and `"ocr_available": true`.

---

## 6. Deploying Frontend to Vercel

1. In Vercel → **Add New Project** → select your new repository.
2. Configure:
   - **Root Directory**: `frontend`
   - **Framework Preset**: `Create React App`
   - **Install Command**: `npm install --legacy-peer-deps`
   - **Build Command**: `npm run build`
   - **Output Directory**: `build`
3. Set Environment Variable:
   - `REACT_APP_API_URL=https://<your-backend-url>`
4. Redeploy after adding env vars (CRA bakes `REACT_APP_*` variables at build time).
5. Ensure Vercel's production URL (`https://your-app.vercel.app`) is added to the backend's `CORS_ORIGINS` list!
6. `frontend/vercel.json` handles SPA fallback rewrites so direct navigation to `/symptoms`, `/reports`, `/hospitals`, `/medicines`, `/dashboard` works without 404s.

---

## 7. Self-Hosted Docker Compose Production Startup

```bash
cp backend/.env.example backend/.env
# Edit backend/.env with production keys, Atlas URI (or mongo:8.3 container), and domain CORS_ORIGINS
docker compose up -d --build
docker compose ps
curl http://localhost:8000/api/health
```

For HTTPS, terminate TLS in front of Nginx using Let's Encrypt / Certbot or Cloudflare Proxy (Full Strict SSL).

---

## 8. File Upload & Storage Strategy

Currently, HealthMitra's `/api/v1/reports/upload`:
- Validates MIME type (`application/pdf`, `image/jpeg`, `image/png`, `image/webp`) and PDF magic bytes (`%PDF`).
- Limits uploads to `MAX_UPLOAD_MB` (default `10 MB`) and caps image resolution (`Image.MAX_IMAGE_PIXELS = 20_000_000`).
- Processes files **in memory** and persists **only encrypted extracted text and structured summaries** in MongoDB — zero unencrypted files left on ephemeral container disks (which reset on Render/Railway restarts!).
- If you later need persistent raw PDF/image archival, add a private **Cloudflare R2** or **AWS S3** bucket with short-lived pre-signed URLs and server-side encryption (SSE).

---

## 9. Publishing to a NEW GitHub Repository

```powershell
cd HealthMitra_Upgrade\final_healthmitra
git init -b main
git add .
git status   # DOUBLE-CHECK that backend/.env and node_modules and .venv are NOT staged!
git commit -m "Initial commit: Consolidated HealthMitra 3.0"
git remote add origin https://github.com/<your-username>/<new-repo-name>.git
git push -u origin main
```

Never push to `Yatharth7651/Healthmitra` or `Jaydeep0832/healthmitra`.

---

## 10. Troubleshooting

| Symptom | Likely Cause | Fix |
|---|---|---|
| Backend fails on startup with `ValidationError: SECRET_KEY` | Missing/short `SECRET_KEY` or invalid `ENCRYPTION_KEY` | Generate valid keys with commands in Section 3 |
| `/api/health` returns `"database": "disconnected"` | Bad `MONGODB_URI` or Atlas IP block | Check Atlas Network Access & URL-encode special password chars |
| Browser shows CORS error | Frontend origin missing from `CORS_ORIGINS` | Add exact `https://...` origin (no trailing slash) to `CORS_ORIGINS` |
| Image OCR returns `503 Service Unavailable` | `tesseract-ocr` binary missing | Deploy backend with **Docker** (`backend/Dockerfile` installs Tesseract) or paste text directly |
| Chatbot/Triage uses fallback despite key set | Invalid/deprecated `GROQ_MODEL` or quota exceeded | Check logs for `[Groq] HTTP ...` and update `GROQ_MODEL` to an active model from Groq Console |
| First API call takes 30–60s on Render | Free-tier cold start | Retry once; consider paid always-on tier for production |
| Old frontend still calls wrong backend URL | `REACT_APP_API_URL` changed without rebuilding | Trigger a fresh frontend build on Vercel/Docker |
