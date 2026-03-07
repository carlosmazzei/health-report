# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Run the report generator
python health-report.py --zip export.zip --fitbod fitbod_export.csv \
  --start 2024-01-01 --end 2024-12-31 --out ./output

# Lint (only dev dependency)
ruff check health-report.py
```

**Required arguments:** `--start`, `--end`, and either `--zip` (Apple Health export ZIP) or `--xml` (pre-extracted XML).
**Optional:** `--fitbod` (Fitbod CSV), `--out` (output directory, defaults to `./`).

The virtual environment is in `.venv/`. Dependencies: `pandas`, `numpy`, `matplotlib`, `seaborn`, `scipy`, `ruff`.

## Architecture

The entire application is a single script: `health-report.py` (~3,800 lines). It takes Apple Health data and optional Fitbod strength training exports and produces a 9-section PDF report, two CSVs, and a text insights file.

### Data Flow

```
Apple Health ZIP/XML  →  parse_xml()   ─┐
Fitbod CSV            →  parse_fitbod() ─┤→ build_daily() → 9 plot_*() functions → build_pdf()
                                         └→ generate_insights() → insights_v4.txt
```

### Key Functions

| Function | Purpose |
|---|---|
| `parse_xml()` (L611) | Streams HealthKit XML via `iterparse()` for memory efficiency; maps 70+ metric identifiers, extracts sleep stages, reconstructs HR zones from workout samples |
| `parse_fitbod()` (L806) | Parses Fitbod CSV; classifies exercises to muscle groups using longest-match; computes volume and Epley 1RM |
| `build_daily()` (L873) | Aggregates all records into a daily pandas DataFrame with 7-day rolling averages; derives lean mass, sleep efficiency, and recovery scores |
| `plot_recovery_dashboard()` (L1132) | Section 1: HRV, RHR, VO2 Max, wrist temperature, HR recovery |
| `plot_sleep()` (L1336) | Section 2: REM/Core/Deep stages, efficiency |
| `plot_training_load()` (L1600) | Section 3: ACWR (Acute:Chronic Workload Ratio), fatigue index |
| `plot_body_composition()` (L1804) | Section 4: weight, lean mass, body fat, Withings segmental data |
| `plot_strength()` (L1999) | Section 5: Fitbod volume trends, 1RM progression, muscle-group frequency |
| `plot_correlations()` (L2372) | Section 6: cross-metric correlation heatmap |
| `plot_running_form()` (L2537) | Section 7: Watch Ultra 2 biomechanics (power, cadence, stride, vertical oscillation, GCT) |
| `plot_wellness()` (L2748) | Section 8: mindfulness, daylight, stand time, activity rings |
| `plot_workout_deepdive()` (L3091) | Section 9: per-session HR zones, VO2 Max classification, AFib events |
| `generate_insights()` (L3445) | Produces narrative text summary with trends and deltas |
| `build_pdf()` (L3574) | Assembles all figures into a single PDF |
| `classify_exercise()` (L568) | Maps exercise name → muscle group using 200+ keyword longest-match |
| `S()` (L110) | Applies the dark matplotlib theme (midnight blue palette) to a figure |

### Data Sources & Metrics

- **Apple Watch Ultra 2**: running biomechanics (power, cadence, stride length, vertical oscillation, ground contact time), HRV, HR, VO2 Max, AFib detection
- **Withings scale**: weight, body fat %, segmental muscle/fat (5 body regions), visceral fat, bone mass
- **Fitbod app**: exercise name, sets, reps, weight — classified into 10 muscle groups

Units are normalized on ingestion (kg/lbs, km/mi, decimal/percentage). Sleep records are assigned to the wake-up date.

### Outputs

| File | Contents |
|---|---|
| `apple_health_report_v4.pdf` | 9-page visual report |
| `apple_health_daily.csv` | Daily metrics (70+ columns) |
| `workouts_detailed.csv` | Per-session workout breakdown |
| `fitbod_processed.csv` | Processed strength training data |
| `insights_v4.txt` | Narrative + statistical summary |
