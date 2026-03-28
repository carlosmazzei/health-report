# CLAUDE.md

This file provides guidance when working with code in this repository.

## Project Overview

This project has two modes:
1. **Legacy CLI** (`health-report.py`, `cli.py`) – generates a static PDF report
2. **Web Dashboard** (`backend/` + `frontend/`) – interactive React dashboard with FastAPI backend

## Commands

### Web Dashboard (primary)

```bash
# Backend (FastAPI + uvicorn)
cd /path/to/project
PYTHONPATH=. uvicorn backend.app.main:app --reload --port 8000

# Frontend (Vite dev server)
cd frontend
npm run dev          # starts on http://localhost:5173

# Frontend type check
cd frontend && npx tsc --noEmit

# Frontend build
cd frontend && npm run build

# Docker (production)
docker-compose up --build    # backend :8000, frontend :3000
```

### Legacy CLI

```bash
python health-report.py --zip export.zip --fitbod fitbod_export.csv \
  --start 2024-01-01 --end 2024-12-31 --out ./output

ruff check health-report.py
```

## Architecture

### Web Dashboard

```
React Frontend (Vite+TS)  ←→  FastAPI Backend  ←→  SQLite DB
     :5173                        :8000              data/health_report.db
```

**Backend** (`backend/app/`):
- `main.py` – FastAPI app, CORS, router registration
- `api/routes/upload.py` – POST /api/upload (ZIP + CSV), background processing
- `api/routes/metrics.py` – GET /api/metrics/* (body-comp, recovery, sleep, etc.)
- `api/routes/workouts.py` – GET /api/workouts, /api/strength, /api/strength/exercises
- `api/routes/analysis.py` – GET /api/analysis/* (trends, recomp, correlations, summary)
- `models/database.py` – SQLAlchemy models (Dataset, DailyMetric, Workout, FitbodSet)
- `services/parser_service.py` – wraps health_report parsers for upload processing
- `services/analysis_service.py` – trend analysis, recomp detection, correlations
- `schemas/api.py` – Pydantic response models

**Frontend** (`frontend/src/`):
- `App.tsx` – routing, global state (dataset, date range)
- `components/dashboard/` – KPICards, RecoveryChart, SleepChart, BodyCompChart, TrainingLoadChart, StrengthChart, RunningFormChart, WellnessChart, CorrelationHeatmap, WorkoutCalendar
- `components/recomp/` – RecompTracker, LeanMassProjection, BodyFatTimeline, MuscleGrowthRadar, StrengthToMassRatio, ProgressiveOverloadTracker, VolumeHeatmap
- `components/layout/` – Sidebar, Header (with date range picker)
- `components/upload/` – FileUpload (drag & drop)
- `pages/` – DashboardPage, UploadPage, BodyCompPage, StrengthPage, RecoveryPage, SleepPage, TrainingPage, RunningPage, WellnessPage, RecompPage, CorrelationsPage
- `hooks/` – useApi, useDateRange
- `lib/api.ts` – typed API client
- `types/metrics.ts` – shared TypeScript interfaces

### Existing Modules (reused by backend)

- `health_report/parsers/` – Apple Health XML + Fitbod CSV parsers
- `health_report/processing/` – DataProcessor, Analysis_Engine
- `health_report/reporting/` – PDF report sections (legacy)

## Data Sources & Metrics

- **Apple Watch Ultra 2**: running biomechanics, HRV, HR, VO2 Max, AFib detection
- **Withings scale**: weight, body fat %, segmental muscle/fat, visceral fat, bone mass
- **Fitbod app**: exercise name, sets, reps, weight — classified into 10 muscle groups

Units are normalized on ingestion (kg/lbs, km/mi, decimal/percentage). Sleep records are assigned to the wake-up date.
