# AquaShare — Neighbourhood Water Intelligence & Fair-Distribution Platform

> **"Every Drop Matters. Every Region Counts."**

AquaShare is a civic water intelligence and transparent, fair-distribution decision-support web application starting with **Villupuram district, Tamil Nadu**. It is built strictly against the attached **AquaShare Software Requirements Specification (Version 1.0)** and the **AquaShare Civic Water Intelligence** design system.

## Key Principles (Data Honesty & Safety)

- **Provenance First:** Every dataset is registered with publisher, source URL, licence, observation period, CRS, and explicit `data_type` (`actual`, `sample`, or `simulated`).
- **No Fabricated Actuals:** Demonstration records shipped in this MVP are explicitly labelled **Sample Data** or **Simulated Data**, never presented as official government observations.
- **Missing Data Stays Missing:** Unknown rainfall or groundwater values are stored as `null` and rendered as visible gaps — never silently replaced with zero.
- **Advisory Only:**
  - Drought results are transparent **indicators**, not forecasts or official declarations.
  - Satellite outputs estimate **surface water area (ha)**, not water volume.
  - Fair-distribution proposals prioritize minimum drinking-water needs (55 LPCD editable starting norm), require **human review**, and never control physical infrastructure.
- **Privacy Protected:** Community shortage reports start as `pending` until verified by an administrator. Public APIs never expose tracking hashes, contact details, or exact coordinates.

## Project Structure (SRS Section 15.2)

```text
aquashare/
  backend/
    app/
      api/         # REST v1 routes & auth/RBAC/rate-limit dependencies
      core/        # config, SQLAlchemy database, bcrypt/JWT security, rate limiter
      models/      # 13 SQLAlchemy ORM entities with constraints & indexes
      schemas/     # Pydantic v2 validation schemas
      services/    # pure calculations, atomic CSV/GeoJSON importer, sample seed
      main.py      # FastAPI entry point
    tests/         # Pytest suite covering SRS Section 18.1 (TC-01 to TC-11, BR-04)
    requirements.txt
    .env.example
  frontend/
    src/
      components/  # DataTypeBadge, StatusBadge, WaterMapCanvas (Leaflet)
      pages/       # All 10 SRS screens
      services/    # API client
      styles/      # Vanilla CSS design system (responsive 360px → desktop)
      App.jsx
      main.jsx
  data/            # raw/, processed/, sample/
  scripts/         # future offline dataset processing scripts
  docs/            # SRS & diagrams
  README.md
```

## Quick Start

### 1. Backend (FastAPI + SQLite)

```bash
cd aquashare/backend
python3 -m venv .venv
source .venv/bin/activate        # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Interactive OpenAPI docs: `http://localhost:8000/docs`

### 2. Frontend (React + Vite + Leaflet)

```bash
cd aquashare/frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Local Development Demo Accounts

When `AQUASHARE_ENV=development` (default), two local demo accounts are created on first boot if the `users` table is empty. Override them with environment variables in any shared environment:

- **Administrator** (`admin`): `AQUASHARE_DEMO_ADMIN_PASSWORD` (dev default: `AquaAdmin@2026`)
- **Analyst** (`analyst`): `AQUASHARE_DEMO_ANALYST_PASSWORD` (dev default: `AquaAnalyst@2026`)

> Always change credentials and set a strong `AQUASHARE_SECRET_KEY` before deploying. Never commit `.env` files to Git.

## Running Tests

### Backend (Pytest)
```bash
cd aquashare/backend
PYTHONPATH=. .venv/bin/pytest -v
```

### Frontend Build Check
```bash
cd aquashare/frontend
npm run build
```

## Migrating to PostgreSQL + PostGIS

Set `AQUASHARE_DATABASE_URL` in your environment to your PostgreSQL connection string (for example, `postgresql+psycopg://user:pass@localhost:5432/aquashare`). Geometry columns are stored as GeoJSON text during the SQLite MVP stage and can be converted to PostGIS `GEOMETRY(Geometry, 4326)` columns with spatial indexes in production.
