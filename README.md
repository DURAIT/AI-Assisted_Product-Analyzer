# ReviewLens — AI Shopping Intelligence SaaS

Search in **English, Tamil (தமிழ்) or Tanglish**. ReviewLens understands the query, asks follow-up questions if it is too vague, compares listings across platforms, and recommends what to buy.

**Stack:** FastAPI · SQLAlchemy 2 · PostgreSQL · React (Vite) + Recharts · Docker Compose

## Features

- Multi-user accounts with JWT sessions, Change Password, Forgot Password, recovery Gmail, and Gmail 2FA
- English / Tamil / Tanglish search with product-aware filter chips and a Quick Clarify panel
- Five categories: Product, Food, Grocery, Medicine, Dress — platform picker follows the detected category
- SerpAPI live Google Shopping with honest demo fallback (`Live Data` vs `Sample Estimate`)
- Instant client-side re-scoring (Balanced, Lowest Price, Highest Rated, Fastest Delivery, custom weights)
- Deal Score verdict, WhatsApp summary, CSV export, Recharts, shortlist, history, and VS compare
- Four themes: Aurora Indigo, Midnight Neon, Warm Sunset, Emerald Breeze
- Installable PWA, desktop sidebar, mobile bottom tabs and product cards
- Native Android and iOS apps via Ionic Capacitor, plus GitHub Actions APK builds

## Local run

```bash
# Backend (http://127.0.0.1:8000)
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # optional keys
SEED_ON_STARTUP=true AUTH_DEV_EXPOSE_OTP=true .venv/bin/uvicorn app.main:app --reload

# Frontend (http://localhost:5173)
cd frontend
npm install
npm run dev
```

Demo account (when `SEED_ON_STARTUP=true`): `demo@reviewlens.app` / `ReviewLens123`

Tests: `cd backend && .venv/bin/pytest`

## Docker Compose (VPS)

```bash
cp .env.example .env
docker compose up --build -d
```

- Frontend: `http://127.0.0.1:8092`
- Backend: `http://127.0.0.1:8012`
- Postgres volume: `reviewlens_pgdata`

Put Nginx or Caddy on the VPS in front of port 8092 and terminate TLS there.

## Mobile apps

See [MOBILE_BUILD.md](MOBILE_BUILD.md) for sideloading the Android APK, adding the iPhone PWA from Safari, and building a signed iOS app for TestFlight.

```bash
cd frontend
npm install
npm run build:mobile    # production API + Capacitor sync
npm run cap:android     # open Android Studio
npm run cap:ios         # open Xcode
```

## Gmail SMTP

Set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, and `SMTP_USE_TLS` in `.env`. Use a Gmail app password. If SMTP is missing, OTP endpoints return HTTP 503 unless `AUTH_DEV_EXPOSE_OTP=true` (local tests only).

## Data sources

Without `SERPAPI_KEY`, listings are sample estimates and are labelled in the UI. Medicine results are price comparisons only — check prescriptions and consult a pharmacist or doctor.
