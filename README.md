# AquaShare — Civic Water Intelligence & Fair-Distribution Platform

> **"Every Drop Matters. Every Region Counts."**

AquaShare is a civic water intelligence and transparent, fair-distribution decision-support web application covering **Villupuram District (Tamil Nadu)** and **Puducherry**, with a live region switcher in the top navigation bar.

## Data Honesty & Provenance

- **Actual Geographic Data (OpenStreetMap · ODbL 1.0):** District boundaries and **39 real named waterbody polygons** (`30` in Villupuram including *Kazhuveli Eri*, *Marakkanam Lake*, and *Veedur dam reservoir*; `9` in Puducherry including *Usteri Lake*, *Bahour Lake*, *Velrampet Lake*, *Kanakan Lake*, and *Theppa Kulam*) fetched via Nominatim & Overpass API and stored under [`data/processed/`](data/processed/).
- **Sample / Simulated Monitoring Data:** Rainfall, groundwater, satellite NDWI scenes, and demo community reports are explicitly labelled **`sample`** or **`simulated`**, never mixed into `actual` totals (BR-05).
- **Missing Data Stays Missing:** Unknown rainfall or groundwater values are stored as `null` and rendered as visible gaps — never silently replaced with zero (FR-33).
- **Advisory Only:**
  - Drought results are transparent **indicators**, not forecasts or official declarations.
  - Satellite outputs estimate **surface water area (ha)**, not water volume.
  - Fair-distribution proposals prioritize minimum drinking-water needs (55 LPCD editable starting norm), require **human review**, and never control physical infrastructure.
- **Privacy Protected:** Community shortage reports start as `pending` until verified by an administrator. Public APIs never expose tracking hashes, contact details, or exact coordinates.

## Project Structure

```text
aquashare/
  backend/
    app/
      api/         # REST v1 routes (with ?region=all|villupuram|puducherry) & auth/RBAC deps
      core/        # config, SQLAlchemy database, bcrypt/JWT security, rate limiter
      models/      # 13 SQLAlchemy ORM entities with constraints & indexes
      schemas/     # Pydantic v2 validation schemas
      services/    # pure calculations, atomic CSV/GeoJSON importer, OSM + sample seed
      main.py      # FastAPI entry point
    tests/         # Pytest suite covering SRS Section 18.1 (TC-01 to TC-11, BR-04)
    requirements.txt
    .env.example
  frontend/
    src/
      components/  # DataTypeBadge, StatusBadge, WaterMapCanvas (Leaflet)
      pages/       # All 10 SRS screens
      services/    # API client with region support
      styles/      # Vanilla CSS design system (responsive 360px → desktop)
      App.jsx
      main.jsx
    vercel.json    # Vercel SPA deployment config
  data/
    processed/     # Real OpenStreetMap GeoJSON boundaries & waterbodies
    sample/        # Additional labelled sample/simulated CSV & GeoJSON files
  scripts/
    fetch_osm_gis.py     # Fetch real OSM boundaries & named waterbodies
    load_sample_data.py  # Idempotent sample dataset importer
  render.yaml      # Render Blueprint for FastAPI backend
  README.md
```

## Quick Start (Local Development)

### 1. Backend (FastAPI + SQLite)

```bash
cd aquashare
python3 -m venv backend/.venv
source backend/.venv/bin/activate        # On Windows: backend\.venv\Scripts\activate
pip install -r backend/requirements.txt
uvicorn app.main:app --app-dir backend --reload --port 8000
```

Interactive OpenAPI docs: `http://localhost:8000/docs`

### 2. Frontend (React + Vite + Leaflet)

```bash
cd aquashare/frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Deploy Live Online (Free: Render + Vercel)

### Step 1: Deploy Backend on Render
1. Go to [render.com](https://render.com) → sign in with GitHub → **New → Blueprint** (or **Web Service**) and select `Tharun08523/aquashare`.
2. Render automatically reads [`render.yaml`](render.yaml) (it runs from the repo root so `data/processed/*_osm.geojson` is included).
3. When prompted, set:
   - `AQUASHARE_DEMO_ADMIN_PASSWORD` — choose a strong password
   - `AQUASHARE_DEMO_ANALYST_PASSWORD` — choose a strong password
   - `AQUASHARE_CORS_ORIGINS` — your Vercel URL (update after Step 2)
4. Deploy and copy your backend URL (e.g., `https://aquashare-api.onrender.com`).

> **Note:** On Render's free tier, SQLite resets when the service sleeps/restarts and automatically re-seeds the real OSM waterbodies and sample data. Connect PostgreSQL via `AQUASHARE_DATABASE_URL` for persistent production storage.

### Step 2: Deploy Frontend on Vercel
1. Go to [vercel.com](https://vercel.com) → sign in with GitHub → **Add New → Project** → import `Tharun08523/aquashare`.
2. Set **Root Directory** to `frontend`. Vercel automatically reads [`frontend/vercel.json`](frontend/vercel.json).
3. Add Environment Variable:
   - `VITE_API_BASE` = `https://aquashare-api.onrender.com/api/v1` (your Render URL + `/api/v1`)
4. Deploy, copy your Vercel URL (e.g., `https://aquashare-xxx.vercel.app`), then set `AQUASHARE_CORS_ORIGINS` on Render to that exact URL (no trailing slash) and redeploy the backend once.

## Running Tests

```bash
cd aquashare/backend
PYTHONPATH=. .venv/bin/pytest -v
```

```bash
cd aquashare/frontend
npm run build
```

## Local Development Demo Accounts

When `AQUASHARE_ENV=development`, two demo accounts are created on first boot if the `users` table is empty. Override them with environment variables in any shared/deployed environment:

- **Administrator** (`admin`): `AQUASHARE_DEMO_ADMIN_PASSWORD` (dev default: `AquaAdmin@2026`)
- **Analyst** (`analyst`): `AQUASHARE_DEMO_ANALYST_PASSWORD` (dev default: `AquaAnalyst@2026`)

> Always set strong passwords and `AQUASHARE_SECRET_KEY` in production. Never commit `.env` files to Git.
