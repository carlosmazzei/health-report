# CLAUDE.md

This file provides guidance when working with code in this repository.

## Project Overview

Health report system that processes Apple Health + Fitbod data into visualizations and insights. Two interfaces:
1. **Web Dashboard** (`api/` + `frontend/`) — interactive React dashboard with FastAPI backend
2. **CLI** (`cli.py`) — generates a static PDF report

## Commands

### Setup

```bash
uv sync --extra api --extra dev   # install all deps into .venv
```

### Web Dashboard (primary)

```bash
# Backend (FastAPI + uvicorn)
PYTHONPATH=. uv run uvicorn api.main:app --reload --port 8000

# Frontend (Vite dev server)
cd frontend && npm run dev    # http://localhost:5173

# Frontend type check & build
cd frontend && npm run build

# Docker (production)
docker-compose up --build     # api :8000, frontend :3000
```

### CLI

```bash
uv run python cli.py --zip export.zip --fitbod fitbod.csv \
  --start 2024-01-01 --end 2024-12-31 --out ./output
```

### Testing & Linting

```bash
uv run pytest tests/
uv run ruff check .

# Frontend
cd frontend && npx tsc --noEmit
```

## Architecture

```
health-report/
├── health_report/         # Core library (parsers, processing, reporting)
│   ├── parsers/           #   Apple Health XML, Fitbod CSV, base parser
│   ├── processing/        #   DataProcessor, daily metrics builder
│   ├── reporting/         #   PDF report sections (legacy CLI)
│   ├── config/            #   YAML config schema & manager
│   ├── visualization/     #   Matplotlib theme & engine
│   └── utils/             #   Logging, error handling
│
├── api/                   # FastAPI backend
│   ├── main.py            #   App entry point, CORS, router registration
│   ├── routes/            #   upload, metrics, workouts, analysis
│   ├── models/            #   SQLAlchemy models (Dataset, DailyMetric, Workout, FitbodSet)
│   ├── schemas/           #   Pydantic response models
│   └── services/          #   parser_service (wraps health_report), analysis_service
│
├── frontend/              # React + Vite + TypeScript + Recharts
│   └── src/
│       ├── components/    #   dashboard/, recomp/, layout/, upload/
│       ├── pages/         #   11 pages (Dashboard, Upload, Recovery, Sleep, etc.)
│       ├── hooks/         #   useApi, useDateRange, useUploadProgress
│       ├── lib/api.ts     #   Typed API client
│       └── types/         #   Shared TypeScript interfaces
│
├── docker/                # Dockerfiles
│   ├── api.Dockerfile
│   └── frontend.Dockerfile
│
├── cli.py                 # CLI entry point
├── pyproject.toml         # Python deps (core + [api] + [dev] extras)
├── docker-compose.yml
└── tests/
```

### Data Flow

```
Apple Health ZIP/XML  →  health_report.parsers  ─┐
Fitbod CSV            →  health_report.parsers  ─┤→ processing.processor → api.services → SQLite
                                                  └→ api.routes → JSON → React frontend
```

### Key API Routes

| Route | Purpose |
|---|---|
| `POST /api/upload` | Upload Apple Health ZIP + Fitbod CSV, background processing |
| `GET /api/datasets/{id}/progress` | SSE stream for processing progress |
| `GET /api/metrics/*` | Daily metrics (recovery, sleep, body-comp, training-load, running, wellness) |
| `GET /api/workouts` | Workout list |
| `GET /api/strength` | Strength training volume + 1RM data |
| `GET /api/analysis/*` | Trends, recomp status, correlations, summary |

## Data Sources & Metrics

- **Apple Watch Ultra 2**: running biomechanics, HRV, HR, VO2 Max, AFib detection
- **Withings scale**: weight, body fat %, segmental muscle/fat, visceral fat, bone mass
- **Fitbod app**: exercise name, sets, reps, weight — classified into 10 muscle groups

Units are normalized on ingestion (kg/lbs, km/mi, decimal/percentage). Sleep records are assigned to the wake-up date.
