"""
╔══════════════════════════════════════════════════════════════════════════════╗
║     APPLE HEALTH + WATCH ULTRA 2 + FITBOD — FITNESS REPORT v4                ║
║                                                                              ║
║  EVERYTHING from v3, PLUS new Watch Ultra 2 exclusives:                      ║
║                                                                              ║
║  NEW in v4:                                                                  ║
║   • Running Form Analytics (Ultra 2 biomechanics sensors)                    ║
║       – Running Power (watts) trend + efficiency vs cadence                  ║
║       – Cadence (steps/min) — optimal 170–180 spm zone                       ║
║       – Stride Length — pace efficiency over time                            ║
║       – Vertical Oscillation — energy waste index (cm)                       ║
║       – Ground Contact Time — less = faster runner (ms)                      ║
║       – Running Form Score — composite of all 5 form metrics                 ║
║   • Walking Quality Dashboard                                                ║
║       – Walking Steadiness — fall risk & balance health                      ║
║       – Walking Speed + Step Length + Asymmetry %                            ║
║       – Stair climbing health (flights/day trend)                            ║
║   • Wellness Habits Section                                                  ║
║       – Mindful Minutes — meditation & breathing trend                       ║
║       – Time in Daylight — mood & circadian rhythm proxy                     ║
║       – Stand hours vs sedentary risk                                        ║
║       – Sleep × Activity rings completion rate                               ║
║   • WorkoutStatistics per-session parsing                                    ║
║       – Per-workout: avg HR, max HR, calories, distance                      ║
║       – HR zone reconstruction from raw HR samples within workout            ║
║       – Workout efficiency score (cal/min) by type                           ║
║   • AFib Detection Events timeline                                           ║
║   • Cardio Fitness Classification (VO2 Max age/sex reference bands)          ║
║   • Monthly Progression Report — all KPIs month-over-month delta table       ║
║                                                                              ║
║  Built on v3 (recovery, sleep architecture, ACWR, Withings, Fitbod)          ║
╚══════════════════════════════════════════════════════════════════════════════╝

Usage:
    python apple_health_analyzer_v4.py \\
        --zip export.zip \\
        --fitbod fitbod_export.csv \\
        --start 2024-01-01 --end 2024-12-31 \\
        --out ./report_v4

Outputs:
    apple_health_report_v4.pdf      ← 9-section comprehensive PDF
    apple_health_daily.csv          ← full daily metrics table
    workouts_detailed.csv           ← per-session workout breakdown
    fitbod_processed.csv            ← processed strength data
    insights_v4.txt                 ← narrative + statistical summary
"""

import argparse, os, sys, zipfile, warnings, json
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from collections import defaultdict
from textwrap import wrap

warnings.filterwarnings("ignore")

import pandas as pd
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.patches as mpatches
import matplotlib.gridspec as mgridspec
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch
import seaborn as sns
from scipy import stats
from scipy.signal import savgol_filter

# ════════════════════════════════════════════════════════════
# PALETTE
# ════════════════════════════════════════════════════════════

C = {
    "bg": "#08090F",
    "panel": "#12141F",
    "card": "#1A1D2E",
    "border": "#272B42",
    "accent": "#4F9EFF",
    "green": "#22D37A",
    "orange": "#FF8C42",
    "red": "#FF4D6A",
    "purple": "#9B7FEA",
    "teal": "#1FCECB",
    "yellow": "#FFD166",
    "pink": "#FF6FA8",
    "cyan": "#00C9FF",
    "lime": "#A3E635",
    "text": "#E8EDF8",
    "sub": "#6B7594",
    "grid": "#1E2135",
    # HR Zone colors (Z1–Z5)
    "z1": "#4F9EFF",  # easy
    "z2": "#22D37A",  # fat burn
    "z3": "#FFD166",  # aerobic
    "z4": "#FF8C42",  # threshold
    "z5": "#FF4D6A",  # max
    # Sleep stage colors
    "sleep_rem": "#9B7FEA",
    "sleep_core": "#4F9EFF",
    "sleep_deep": "#1FCECB",
    "sleep_awake": "#FF4D6A",
}


def S():
    plt.rcParams.update(
        {
            "figure.facecolor": C["bg"],
            "axes.facecolor": C["panel"],
            "axes.edgecolor": C["border"],
            "axes.labelcolor": C["text"],
            "axes.titlecolor": C["text"],
            "axes.titlesize": 11,
            "axes.labelsize": 9,
            "xtick.color": C["sub"],
            "ytick.color": C["sub"],
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "grid.color": C["grid"],
            "grid.linewidth": 0.5,
            "text.color": C["text"],
            "legend.facecolor": C["card"],
            "legend.edgecolor": C["border"],
            "legend.fontsize": 8,
            "font.family": "DejaVu Sans",
            "font.size": 9,
        }
    )


# ════════════════════════════════════════════════════════════
# HEALTHKIT IDENTIFIER MAPS
# ════════════════════════════════════════════════════════════

QUANTITY_RECORDS = {
    # Body composition (Withings)
    "HKQuantityTypeIdentifierBodyMass": ("weight_kg", "mean"),
    "HKQuantityTypeIdentifierBodyFatPercentage": ("body_fat_pct", "mean"),
    "HKQuantityTypeIdentifierLeanBodyMass": ("lean_mass_kg", "mean"),
    "HKQuantityTypeIdentifierBodyMassIndex": ("bmi", "mean"),
    "HKQuantityTypeIdentifierWaistCircumference": ("waist_cm", "mean"),
    "com.withings.HealthKit.BodyVisceral": ("visceral_fat", "mean"),
    "com.withings.HealthKit.BodyMuscleMass": ("muscle_mass_kg", "mean"),
    "com.withings.HealthKit.BodyBoneMass": ("bone_mass_kg", "mean"),
    "com.withings.HealthKit.BodyHydration": ("water_pct", "mean"),
    "com.withings.HealthKit.SegmentalMuscleLeft.Arm": ("seg_muscle_l_arm", "mean"),
    "com.withings.HealthKit.SegmentalMuscleRight.Arm": ("seg_muscle_r_arm", "mean"),
    "com.withings.HealthKit.SegmentalMuscleLeft.Leg": ("seg_muscle_l_leg", "mean"),
    "com.withings.HealthKit.SegmentalMuscleRight.Leg": ("seg_muscle_r_leg", "mean"),
    "com.withings.HealthKit.SegmentalMuscleTrunk": ("seg_muscle_trunk", "mean"),
    "com.withings.HealthKit.SegmentalFatLeft.Arm": ("seg_fat_l_arm", "mean"),
    "com.withings.HealthKit.SegmentalFatRight.Arm": ("seg_fat_r_arm", "mean"),
    "com.withings.HealthKit.SegmentalFatLeft.Leg": ("seg_fat_l_leg", "mean"),
    "com.withings.HealthKit.SegmentalFatRight.Leg": ("seg_fat_r_leg", "mean"),
    "com.withings.HealthKit.SegmentalFatTrunk": ("seg_fat_trunk", "mean"),
    # Apple Watch Ultra 2 — vitals
    "HKQuantityTypeIdentifierRestingHeartRate": ("rhr", "mean"),
    "HKQuantityTypeIdentifierHeartRateVariabilitySDNN": ("hrv", "mean"),
    "HKQuantityTypeIdentifierVO2Max": ("vo2max", "mean"),
    "HKQuantityTypeIdentifierOxygenSaturation": ("spo2", "mean"),
    "HKQuantityTypeIdentifierRespiratoryRate": ("resp_rate", "mean"),
    "HKQuantityTypeIdentifierAppleSleepingWristTemperature": (
        "wrist_temp_delta",
        "mean",
    ),
    "HKQuantityTypeIdentifierHeartRateRecoveryOneMinute": ("hr_recovery", "mean"),
    "HKQuantityTypeIdentifierHeartRate": ("hr_sample", "mean"),
    "HKQuantityTypeIdentifierBloodPressureSystolic": ("bp_sys", "mean"),
    "HKQuantityTypeIdentifierBloodPressureDiastolic": ("bp_dia", "mean"),
    # Training load
    "HKQuantityTypeIdentifierPhysicalEffort": ("physical_effort", "mean"),
    # ── APPLE WATCH ULTRA 2 RUNNING FORM METRICS (watchOS 9+) ──────────────
    "HKQuantityTypeIdentifierRunningPower": ("run_power_w", "mean"),
    "HKQuantityTypeIdentifierRunningSpeed": ("run_speed_mps", "mean"),
    "HKQuantityTypeIdentifierRunningCadence": ("run_cadence_spm", "mean"),
    "HKQuantityTypeIdentifierRunningStrideLength": ("run_stride_m", "mean"),
    "HKQuantityTypeIdentifierRunningVerticalOscillation": ("run_vert_osc_cm", "mean"),
    "HKQuantityTypeIdentifierRunningGroundContactTime": ("run_gct_ms", "mean"),
    # ── WALKING QUALITY METRICS ─────────────────────────────────────────────
    "HKQuantityTypeIdentifierAppleWalkingSteadiness": ("walk_steadiness", "mean"),
    "HKQuantityTypeIdentifierWalkingSpeed": ("walk_speed_mps", "mean"),
    "HKQuantityTypeIdentifierWalkingStepLength": ("walk_step_m", "mean"),
    "HKQuantityTypeIdentifierWalkingAsymmetryPercentage": ("walk_asymmetry", "mean"),
    "HKQuantityTypeIdentifierWalkingDoubleSupportPercentage": (
        "walk_dbl_support",
        "mean",
    ),
    "HKQuantityTypeIdentifierStairAscentSpeed": ("stair_up_mps", "mean"),
    "HKQuantityTypeIdentifierStairDescentSpeed": ("stair_dn_mps", "mean"),
    # ── WELLNESS / LIFESTYLE ─────────────────────────────────────────────────
    "HKQuantityTypeIdentifierTimeInDaylight": ("daylight_min", "sum"),
    "HKQuantityTypeIdentifierUnderwaterDepth": ("dive_depth_m", "max"),
    "HKQuantityTypeIdentifierWaterTemperature": ("water_temp_c", "mean"),
    "HKQuantityTypeIdentifierDistanceCycling": ("dist_cycling_km", "sum"),
    # Activity (sum metrics)
    "HKQuantityTypeIdentifierActiveEnergyBurned": ("active_cal", "sum"),
    "HKQuantityTypeIdentifierBasalEnergyBurned": ("bmr_cal", "mean"),
    "HKQuantityTypeIdentifierStepCount": ("steps", "sum"),
    "HKQuantityTypeIdentifierDistanceWalkingRunning": ("distance_km", "sum"),
    "HKQuantityTypeIdentifierFlightsClimbed": ("flights", "sum"),
    "HKQuantityTypeIdentifierAppleExerciseTime": ("exercise_min", "sum"),
    "HKQuantityTypeIdentifierAppleStandTime": ("stand_min", "sum"),
    "HKQuantityTypeIdentifierEnvironmentalAudioExposure": ("noise_db", "mean"),
    "HKQuantityTypeIdentifierHeadphoneAudioExposure": ("headphone_db", "mean"),
}

# Sleep stage value strings in the XML
SLEEP_VALUE_MAP = {
    "HKCategoryValueSleepAnalysisAsleepREM": "rem",
    "HKCategoryValueSleepAnalysisAsleepCore": "core",
    "HKCategoryValueSleepAnalysisAsleepDeep": "deep",
    "HKCategoryValueSleepAnalysisAwake": "awake",
    "HKCategoryValueSleepAnalysisAsleep": "core",  # legacy
    "HKCategoryValueSleepAnalysisAsleepUnspecified": "core",  # legacy
    "HKCategoryValueSleepAnalysisInBed": "inbed",
}
# Raw integer fallback for older exports
SLEEP_INT_MAP = {0: "inbed", 1: "core", 2: "awake", 3: "core", 4: "deep", 5: "rem"}

WORKOUT_LABELS = {
    "HKWorkoutActivityTypeTraditionalStrengthTraining": "Strength",
    "HKWorkoutActivityTypeFunctionalStrengthTraining": "Functional",
    "HKWorkoutActivityTypeHighIntensityIntervalTraining": "HIIT",
    "HKWorkoutActivityTypeRunning": "Running",
    "HKWorkoutActivityTypeCycling": "Cycling",
    "HKWorkoutActivityTypeSwimming": "Swimming",
    "HKWorkoutActivityTypeWalking": "Walking",
    "HKWorkoutActivityTypeYoga": "Yoga",
    "HKWorkoutActivityTypePilates": "Pilates",
    "HKWorkoutActivityTypeElliptical": "Elliptical",
    "HKWorkoutActivityTypeRowing": "Rowing",
    "HKWorkoutActivityTypeCoreTraining": "Core",
    "HKWorkoutActivityTypeCrossTraining": "Cross Training",
    "HKWorkoutActivityTypeMixedCardio": "Mixed Cardio",
    "HKWorkoutActivityTypeOther": "Other",
}

# ═══════════════════════════════════════════════════════════════
# EXERCISE → MUSCLE GROUP CLASSIFIER
# ═══════════════════════════════════════════════════════════════
# Strategy: match by longest keyword substring → wins over shorter.
# This means "hamstring curl" (14 chars) beats "curl" (4 chars),
# correctly classifying "Lying Hamstring Curl" as Hamstrings, not Biceps.
# All keywords are lowercase; exercise names are lowercased before matching.
#
# Canonical chart groups collapse detail for readability:
#   Lats → Back,  Traps → Shoulders,  Biceps+Triceps+Forearms → Arms
# ═══════════════════════════════════════════════════════════════

EXERCISE_KEYWORDS = {
    "Quads": [
        "squat",
        "leg press",
        "leg extension",
        "hack squat",
        "front squat",
        "goblet squat",
        "sumo squat",
        "bulgarian split squat",
        "split squat",
        "lunge",
        "walking lunge",
        "reverse lunge",
        "curtsy lunge",
        "step up",
        "sissy squat",
        "wall sit",
        "box squat",
        "zercher squat",
        "pistol squat",
        "single leg squat",
        "cyclist squat",
        "quad extension",
    ],
    "Hamstrings": [
        "romanian deadlift",
        "stiff leg deadlift",
        "straight leg deadlift",
        "rdl",
        "hamstring curl",
        "leg curl",
        "lying leg curl",
        "seated leg curl",
        "nordic hamstring curl",
        "nordic curl",
        "glute ham raise",
        "ghr",
        "good morning",
        "hip hinge",
        "cable pull through",
        "single leg rdl",
        "single-leg rdl",
    ],
    "Glutes": [
        "hip thrust",
        "glute bridge",
        "single leg hip thrust",
        "barbell glute bridge",
        "cable kickback",
        "donkey kick",
        "fire hydrant",
        "clamshell",
        "hip abduction",
        "abductor machine",
        "sumo deadlift",
        "cable hip extension",
    ],
    "Calves": [
        "calf raise",
        "standing calf raise",
        "seated calf raise",
        "donkey calf raise",
        "calf press",
        "single leg calf",
        "tibialis raise",
        "calf extension",
    ],
    "Chest": [
        "bench press",
        "chest press",
        "push up",
        "push-up",
        "pushup",
        "chest fly",
        "cable fly",
        "pec fly",
        "pec deck",
        "pec minor",
        "incline press",
        "incline bench press",
        "incline dumbbell press",
        "decline press",
        "decline bench",
        "dumbbell chest press",
        "dip",
        "svend press",
        "cable crossover",
        "floor press",
        "dumbbell fly",
        "flat fly",
        "low cable fly",
        "high cable fly",
        "chest dip",
        "landmine press",
    ],
    "Back": [
        "deadlift",
        "pull up",
        "pullup",
        "chin up",
        "chinup",
        "pull-up",
        "chin-up",
        "lat pulldown",
        "seated row",
        "cable row",
        "barbell row",
        "dumbbell row",
        "chest supported row",
        "t-bar row",
        "t bar row",
        "tbar row",
        "seal row",
        "meadows row",
        "kroc row",
        "pendlay row",
        "inverted row",
        "face pull",
        "back extension",
        "hyperextension",
        "good morning",
        "straight arm pulldown",
        "single arm row",
        "one arm row",
        "rack pull",
        "block pull",
        "deficit deadlift",
        "trap bar deadlift",
        "hex bar deadlift",
        "cable pullover",
        "dumbbell pullover",
        "row",
    ],
    "Shoulders": [
        "overhead press",
        "ohp",
        "military press",
        "shoulder press",
        "arnold press",
        "push press",
        "lateral raise",
        "side raise",
        "side lateral raise",
        "front raise",
        "cable lateral raise",
        "machine lateral raise",
        "rear delt",
        "rear fly",
        "reverse fly",
        "band pull apart",
        "face pull",
        "upright row",
        "high pull",
        "pike push up",
        "handstand push up",
        "log press",
        "shrug",
        "barbell shrug",
        "dumbbell shrug",
        "farmer walk",
        "farmer carry",
    ],
    "Biceps": [
        "bicep curl",
        "barbell curl",
        "dumbbell curl",
        "hammer curl",
        "preacher curl",
        "concentration curl",
        "cable curl",
        "incline curl",
        "spider curl",
        "machine curl",
        "reverse curl",
        "zottman curl",
        "21s",
        "ez bar curl",
        "ez-bar curl",
        "cross body curl",
    ],
    "Triceps": [
        "skull crusher",
        "lying tricep extension",
        "close grip bench press",
        "close-grip bench",
        "cgbp",
        "tricep pushdown",
        "tricep extension",
        "overhead tricep extension",
        "cable pushdown",
        "rope pushdown",
        "bar pushdown",
        "tricep kickback",
        "jm press",
        "tricep dip",
        "diamond push up",
        "tricep",
        "triceps",
    ],
    "Core": [
        "plank",
        "side plank",
        "ab wheel",
        "ab rollout",
        "crunch",
        "sit up",
        "sit-up",
        "situp",
        "leg raise",
        "hanging leg raise",
        "hanging knee raise",
        "russian twist",
        "dead bug",
        "pallof press",
        "cable crunch",
        "rollout",
        "dragon flag",
        "hollow hold",
        "hollow body",
        "v up",
        "v-up",
        "toe touch",
        "bicycle crunch",
        "mountain climber",
        "wood chop",
        "woodchop",
        "cable twist",
        "oblique crunch",
        "ab",
        "core",
        "flutter kick",
    ],
    "Cardio": [
        "treadmill",
        "stationary bike",
        "rowing machine",
        "row machine",
        "elliptical",
        "stairmaster",
        "stair climber",
        "jump rope",
        "box jump",
        "jumping jack",
        "sprint intervals",
        "battle rope",
        "sled push",
        "sled pull",
        "prowler",
        "air bike",
        "assault bike",
        "skipping",
        "hiit",
        "cardio",
    ],
    "Full Body": [
        "clean",
        "power clean",
        "hang clean",
        "snatch",
        "hang snatch",
        "clean and jerk",
        "thruster",
        "kettlebell swing",
        "kettlebell clean",
        "turkish get up",
        "tgu",
        "bear complex",
        "man maker",
        "renegade row",
        "devil press",
        "burpee",
    ],
}

# Canonical groups for charting (collapse detail → fewer, cleaner chart categories)
MUSCLE_CANONICAL = {
    "Biceps": "Arms",
    "Triceps": "Arms",
    "Lats": "Back",
    "Traps": "Shoulders",
    "Full Body": "Full Body",
}

MUSCLE_CHART_ORDER = [
    "Quads",
    "Hamstrings",
    "Glutes",
    "Calves",  # Lower body
    "Chest",
    "Back",
    "Shoulders",
    "Arms",  # Upper body
    "Core",
    "Cardio",
    "Full Body",  # Other
]

MUSCLE_COLORS_MAP = {
    "Quads": "#4F9EFF",
    "Hamstrings": "#22D37A",
    "Glutes": "#A3E635",
    "Calves": "#1FCECB",
    "Chest": "#FF8C42",
    "Back": "#9B7FEA",
    "Shoulders": "#FFD166",
    "Arms": "#FF6FA8",
    "Core": "#FF4D6A",
    "Cardio": "#00C9FF",
    "Full Body": "#E8EDF8",
}


def classify_exercise(name):
    """
    Returns the canonical muscle group for a given exercise name.
    Uses longest-match wins to resolve ambiguity (e.g. "hamstring curl"
    beats "curl" → correctly assigns Hamstrings, not Biceps).
    """
    name_lower = name.lower().strip()
    best_muscle = None
    best_score = 0

    for muscle, keywords in EXERCISE_KEYWORDS.items():
        for kw in keywords:
            if kw in name_lower and len(kw) > best_score:
                best_score = len(kw)
                best_muscle = muscle

    if best_muscle is None:
        return "Other"

    # Apply canonical grouping
    return MUSCLE_CANONICAL.get(best_muscle, best_muscle)


# Keep MUSCLE_MAP as legacy alias (used nowhere new, but safe)
MUSCLE_MAP = EXERCISE_KEYWORDS  # backward compat

# ════════════════════════════════════════════════════════════
# PARSING
# ════════════════════════════════════════════════════════════


def unzip(path):
    out = path.replace(".zip", "_extracted")
    print(f"📦 Extracting {os.path.basename(path)}...")
    with zipfile.ZipFile(path, "r") as z:
        z.extractall(out)
    for r, _, files in os.walk(out):
        for f in files:
            if f.endswith(".xml") and "cda" not in f.lower():
                return os.path.join(r, f)
    raise FileNotFoundError("export.xml not found")


def parse_xml(xml_path, t0, t1):
    print(f"🔍 Parsing Apple Health XML...")
    quantity = defaultdict(list)
    sleep_records = []
    workouts = []
    n = 0

    for event, elem in ET.iterparse(xml_path, events=("start",)):
        n += 1
        if n % 300_000 == 0:
            print(f"   {n / 1e6:.1f}M elements processed...")

        tag = elem.tag

        if tag == "Record":
            rtype = elem.get("type", "")

            # ─ Quantity records ─
            mapping = QUANTITY_RECORDS.get(rtype)
            if mapping:
                col, _ = mapping
                try:
                    dt = datetime.fromisoformat(elem.get("startDate", "")[:19])
                    if t0 <= dt <= t1:
                        v = float(elem.get("value", 0))
                        unit = elem.get("unit", "")
                        # unit normalization
                        if col == "weight_kg" and unit == "lb":
                            v *= 0.453592
                        if col == "lean_mass_kg" and unit == "lb":
                            v *= 0.453592
                        if col == "body_fat_pct" and v > 1:
                            v /= 100.0
                        if col == "water_pct" and v > 1:
                            v /= 100.0
                        if col == "spo2" and v > 1:
                            v /= 100.0
                        if col == "distance_km" and "mi" in unit:
                            v *= 1.60934
                        if col == "waist_cm" and "in" in unit:
                            v *= 2.54
                        quantity[col].append({"date": dt, "value": v})
                except (ValueError, TypeError):
                    pass

            # ─ Sleep stages ─
            elif rtype == "HKCategoryTypeIdentifierSleepAnalysis":
                try:
                    dt_start = datetime.fromisoformat(elem.get("startDate", "")[:19])
                    dt_end = datetime.fromisoformat(elem.get("endDate", "")[:19])
                    if t0 <= dt_start <= t1:
                        raw_val = elem.get("value", "")
                        stage = SLEEP_VALUE_MAP.get(raw_val)
                        if stage is None:
                            try:
                                stage = SLEEP_INT_MAP.get(int(float(raw_val)), "core")
                            except:
                                stage = "core"
                        dur_min = (dt_end - dt_start).total_seconds() / 60
                        sleep_records.append(
                            {
                                "date": dt_start,
                                "end": dt_end,
                                "stage": stage,
                                "duration_min": dur_min,
                            }
                        )
                except (ValueError, TypeError):
                    pass

            elem.clear()

        elif tag == "Workout":
            try:
                wtype = elem.get("workoutActivityType", "")
                label = WORKOUT_LABELS.get(
                    wtype, wtype.replace("HKWorkoutActivityType", "")
                )
                dt = datetime.fromisoformat(elem.get("startDate", "")[:19])
                if t0 <= dt <= t1:
                    dur = float(elem.get("duration", 0) or 0)
                    cal = float(elem.get("totalEnergyBurned", 0) or 0)
                    dist = float(elem.get("totalDistance", 0) or 0)
                    # Parse WorkoutStatistics sub-elements for per-session metrics
                    stats_hr_avg = stats_hr_max = stats_power = stats_cadence = None
                    for ws in elem.findall("WorkoutStatistics"):
                        ws_type = ws.get("type", "")
                        if ws_type == "HKQuantityTypeIdentifierHeartRate":
                            try:
                                stats_hr_avg = float(ws.get("average", 0) or 0)
                                stats_hr_max = float(ws.get("maximum", 0) or 0)
                            except:
                                pass
                        elif ws_type == "HKQuantityTypeIdentifierRunningPower":
                            try:
                                stats_power = float(ws.get("average", 0) or 0)
                            except:
                                pass
                        elif ws_type == "HKQuantityTypeIdentifierRunningCadence":
                            try:
                                stats_cadence = float(ws.get("average", 0) or 0)
                            except:
                                pass
                    # Parse MetadataEntry for elevation, METs, weather
                    avg_mets = elev_asc = None
                    for me in elem.findall("MetadataEntry"):
                        k = me.get("key", "")
                        v = me.get("value", "")
                        if k == "HKAverageMETs":
                            try:
                                avg_mets = float(v.split()[0])
                            except:
                                pass
                        elif k == "HKElevationAscended":
                            try:
                                elev_asc = float(v.split()[0]) / 100.0  # cm → m
                            except:
                                pass
                    workouts.append(
                        {
                            "date": dt,
                            "type": label,
                            "duration_min": dur,
                            "calories": cal,
                            "distance_km": dist,
                            "hr_avg": stats_hr_avg,
                            "hr_max": stats_hr_max,
                            "run_power_w": stats_power,
                            "run_cadence": stats_cadence,
                            "avg_mets": avg_mets,
                            "elev_asc_m": elev_asc,
                        }
                    )
            except (ValueError, TypeError):
                pass
            elem.clear()

        elif tag == "Record":
            rtype = elem.get("type", "")
            # AFib history events
            if rtype == "HKCategoryTypeIdentifierAtrialFibrillationBurden":
                try:
                    dt = datetime.fromisoformat(elem.get("startDate", "")[:19])
                    if t0 <= dt <= t1:
                        v = float(elem.get("value", 0) or 0)
                        quantity["afib_burden"].append({"date": dt, "value": v})
                except:
                    pass
            # Mindful sessions (category type — duration from start/end)
            elif rtype == "HKCategoryTypeIdentifierMindfulSession":
                try:
                    dt_s = datetime.fromisoformat(elem.get("startDate", "")[:19])
                    dt_e = datetime.fromisoformat(elem.get("endDate", "")[:19])
                    if t0 <= dt_s <= t1:
                        dur_m = (dt_e - dt_s).total_seconds() / 60
                        quantity["mindful_min"].append({"date": dt_s, "value": dur_m})
                except:
                    pass
            elem.clear()

    print(
        f"✅ Done ({n:,} elements). Parsed {sum(len(v) for v in quantity.values()):,} records, "
        f"{len(sleep_records):,} sleep intervals, {len(workouts):,} workouts"
    )

    # Build DataFrames
    dfs = {}
    for col, rows in quantity.items():
        df = pd.DataFrame(rows)
        df["date"] = pd.to_datetime(df["date"]).dt.normalize()
        dfs[col] = df.sort_values("date")

    sleep_df = (
        pd.DataFrame(sleep_records)
        if sleep_records
        else pd.DataFrame(columns=["date", "end", "stage", "duration_min"])
    )
    if not sleep_df.empty:
        sleep_df["date"] = pd.to_datetime(sleep_df["date"])
        sleep_df["end"] = pd.to_datetime(sleep_df["end"])

    workout_df = (
        pd.DataFrame(workouts)
        if workouts
        else pd.DataFrame(
            columns=["date", "type", "duration_min", "calories", "distance_km"]
        )
    )
    if not workout_df.empty:
        workout_df["date"] = pd.to_datetime(workout_df["date"])
        workout_df = workout_df.sort_values("date").reset_index(drop=True)

    return dfs, sleep_df, workout_df


def parse_fitbod(path, t0, t1):
    if not path or not os.path.exists(path):
        return None
    print(f"💪 Parsing Fitbod CSV...")
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip()
    renames = {
        "Exercise Name": "exercise",
        "Exercise": "exercise",
        "Weight(kg)": "weight_kg",
        "Weight (kg)": "weight_kg",
        "Reps": "reps",
        "Duration(s)": "duration_s",
        "Duration (s)": "duration_s",
        "isWarmup": "warmup",
        "Warmup": "warmup",
        "Note": "note",
        "Date": "date",
        "Distance(m)": "distance_m",
    }
    df = df.rename(columns={k: v for k, v in renames.items() if k in df.columns})
    df["date"] = pd.to_datetime(df["date"], errors="coerce").pipe(
        lambda s: s.dt.tz_convert(None) if s.dt.tz is not None else s
    )
    df = df.dropna(subset=["date"])
    df = df[(df["date"] >= t0) & (df["date"] <= t1)]
    for col in ["weight_kg", "reps", "duration_s"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    if "warmup" in df.columns:
        df = df[~df["warmup"].astype(str).str.lower().isin(["true", "1", "yes"])]
    df["volume_kg"] = df.get("weight_kg", 0) * df.get("reps", 0)
    df["e1rm"] = df.apply(
        lambda r: (
            r["weight_kg"] * (1 + r["reps"] / 30)
            if r["weight_kg"] > 0 and 0 < r["reps"] < 37
            else r["weight_kg"]
        ),
        axis=1,
    )

    # ── Classify every exercise into a canonical muscle group ──────────────
    # Uses longest-keyword-match: "hamstring curl" beats "curl" → Hamstrings not Arms.
    # Covers 200+ Fitbod exercise names without relying on equipment names.
    df["muscle_group"] = df["exercise"].apply(classify_exercise)

    # Summary of coverage
    classified = (df["muscle_group"] != "Other").sum()
    unclassified = df[df["muscle_group"] == "Other"]["exercise"].unique()
    pct = 100 * classified / max(len(df), 1)
    print(
        f"   💪 Muscle classification: {pct:.0f}% of sets classified ({len(df) - classified} unclassified)"
    )
    if len(unclassified) > 0:
        print(f"   ⚠  Unclassified exercises: {list(unclassified[:10])}")

    df = df.reset_index(drop=True)
    print(
        f"   ✅ {len(df):,} sets, {df['exercise'].nunique()} exercises, "
        f"{df['muscle_group'].nunique()} muscle groups"
    )
    return df


# ════════════════════════════════════════════════════════════
# DAILY AGGREGATION
# ════════════════════════════════════════════════════════════


def build_daily(dfs, sleep_df, workout_df, t0, t1):
    idx = pd.date_range(pd.Timestamp(t0).normalize(), pd.Timestamp(t1).normalize(), freq="D")
    D = pd.DataFrame(index=idx)
    D.index.name = "date"

    for col, (name, method) in QUANTITY_RECORDS.items():
        if name not in dfs:
            continue
        df = dfs[name].copy()
        df = df.set_index("date").sort_index()
        agg = (
            df.groupby(df.index)["value"].sum()
            if method == "sum"
            else df.groupby(df.index)["value"].mean()
        )
        D[name] = agg

    # Derived lean mass
    if "lean_mass_kg" not in D.columns or D["lean_mass_kg"].isna().all():
        if "weight_kg" in D.columns and "body_fat_pct" in D.columns:
            D["lean_mass_kg"] = D["weight_kg"] * (1 - D["body_fat_pct"])

    # ─ Sleep aggregation ─
    if not sleep_df.empty:
        # Assign sleep to the morning after (sleep date = wake-up date)
        sd = sleep_df.copy()
        sd["sleep_date"] = sd["date"].apply(
            lambda d: (
                (d + timedelta(hours=12)).normalize()
                if d.hour < 14
                else (d + timedelta(days=1)).normalize()
            )
        )
        for stage in ["rem", "core", "deep", "awake"]:
            s = sd[sd["stage"] == stage].groupby("sleep_date")["duration_min"].sum()
            D[f"sleep_{stage}_min"] = s
        # Total sleep
        D["sleep_total_min"] = D[
            ["sleep_rem_min", "sleep_core_min", "sleep_deep_min"]
        ].sum(axis=1)
        D["sleep_awake_min"] = D.get("sleep_awake_min", pd.Series(dtype=float))
        # Sleep efficiency
        inbed = sd[sd["stage"] == "inbed"].groupby("sleep_date")["duration_min"].sum()
        D["sleep_inbed_min"] = inbed
        D["sleep_efficiency"] = np.where(
            D["sleep_inbed_min"] > 0,
            D["sleep_total_min"] / D["sleep_inbed_min"] * 100,
            np.nan,
        )

    # ─ Daily workout load (sum active cal) for ACWR ─
    if not workout_df.empty:
        wdf = workout_df.copy()
        wdf["day"] = wdf["date"].dt.normalize()
        daily_load = wdf.groupby("day")["calories"].sum()
        D["workout_load"] = daily_load

    # ─ Rolling averages ─
    roll_cols = [
        "weight_kg",
        "lean_mass_kg",
        "body_fat_pct",
        "rhr",
        "hrv",
        "vo2max",
        "wrist_temp_delta",
        "hr_recovery",
        "spo2",
        "resp_rate",
        "noise_db",
        "seg_muscle_l_arm",
        "seg_muscle_r_arm",
        "seg_muscle_trunk",
        "seg_muscle_l_leg",
        "seg_muscle_r_leg",
        "muscle_mass_kg",
        "sleep_rem_min",
        "sleep_deep_min",
        "sleep_total_min",
        "sleep_efficiency",
        # New v4 running form
        "run_power_w",
        "run_cadence_spm",
        "run_stride_m",
        "run_vert_osc_cm",
        "run_gct_ms",
        # New v4 walking quality
        "walk_steadiness",
        "walk_speed_mps",
        "walk_asymmetry",
        # New v4 wellness
        "daylight_min",
        "mindful_min",
        "flights",
        "steps",
        "active_cal",
        "walk_dbl_support",
    ]
    for c in roll_cols:
        if c in D.columns:
            D[f"{c}_7d"] = D[c].rolling(7, min_periods=2).mean()

    # ─ ACWR — Acute:Chronic Workload Ratio ─
    if "workout_load" in D.columns:
        D["acwr_acute"] = D["workout_load"].rolling(7, min_periods=1).mean()
        D["acwr_chronic"] = D["workout_load"].rolling(28, min_periods=7).mean()
        D["acwr"] = D["acwr_acute"] / D["acwr_chronic"].replace(0, np.nan)

    # ─ Running Form Score (composite of form metrics) ─
    run_form_parts = []
    run_form_weights = []
    # Cadence: optimal 170-180 spm; penalize deviation from 175
    if "run_cadence_spm" in D.columns and D["run_cadence_spm"].notna().any():
        cadence_score = 100 - (D["run_cadence_spm"] - 175).abs().clip(0, 30) * (
            100 / 30
        )
        run_form_parts.append(cadence_score)
        run_form_weights.append(2)
    # GCT: lower = better; reference <240ms = elite, >300ms = novice
    if "run_gct_ms" in D.columns and D["run_gct_ms"].notna().any():
        gct_score = 100 - (D["run_gct_ms"].clip(200, 320) - 200) * (100 / 120)
        run_form_parts.append(gct_score)
        run_form_weights.append(2)
    # Vertical osc: lower = better; <6cm = elite, >10cm = wasteful
    if "run_vert_osc_cm" in D.columns and D["run_vert_osc_cm"].notna().any():
        osc_score = 100 - (D["run_vert_osc_cm"].clip(4, 12) - 4) * (100 / 8)
        run_form_parts.append(osc_score)
        run_form_weights.append(1)
    if run_form_parts:
        w_sum = sum(run_form_weights)
        D["run_form_score"] = (
            sum(p * w for p, w in zip(run_form_parts, run_form_weights)) / w_sum
        )
        D["run_form_score_7d"] = D["run_form_score"].rolling(7, min_periods=2).mean()

    # ─ Walking Steadiness classification ─
    if "walk_steadiness" in D.columns and D["walk_steadiness"].notna().any():
        # Apple reports as 0-1 percentage; OK>=0.93, Low<0.93, Very Low<0.80
        D["walk_steadiness_class"] = pd.cut(
            D["walk_steadiness"],
            bins=[-np.inf, 0.80, 0.93, np.inf],
            labels=["Very Low", "Low", "OK"],
        )

    # ─ Cardio Fitness Zone (VO2Max reference for males 30-39) ─
    # Zones: Poor<38, Fair 38-43.9, Good 44-51, Excellent 51-56, Superior>56
    if "vo2max" in D.columns and D["vo2max"].notna().any():
        D["vo2max_zone"] = pd.cut(
            D["vo2max"],
            bins=[0, 38, 43.9, 51, 56, np.inf],
            labels=["Poor", "Fair", "Good", "Excellent", "Superior"],
        )

    # ─ Recovery Score (composite, 0–100) ─
    # Based on: HRV (higher=better), RHR (lower=better), sleep_total (higher=better),
    # wrist_temp (near 0=better)
    def zscore(s, invert=False):
        m, sd = s.rolling(28, min_periods=7).mean(), s.rolling(28, min_periods=7).std()
        z = (s - m) / sd.replace(0, np.nan)
        return -z if invert else z

    scores = []
    weights = []
    if "hrv" in D.columns:
        scores.append(zscore(D["hrv"]))
        weights.append(3)
    if "rhr" in D.columns:
        scores.append(zscore(D["rhr"], invert=True))
        weights.append(2)
    if "sleep_total_min" in D.columns:
        scores.append(zscore(D["sleep_total_min"]))
        weights.append(2)
    if "wrist_temp_delta" in D.columns:
        scores.append(zscore(-D["wrist_temp_delta"].abs()))
        weights.append(1)
    if scores:
        total_w = sum(weights)
        composite = sum(s * w for s, w in zip(scores, weights)) / total_w
        # Clip + normalize to 0–100
        D["recovery_score"] = (composite.clip(-3, 3) + 3) / 6 * 100

    return D


# ════════════════════════════════════════════════════════════
# STATISTICS
# ════════════════════════════════════════════════════════════


def trend(series):
    s = series.dropna()
    if len(s) < 4:
        return None, None, None, None
    x = np.arange(len(s))
    sl, ic, r, p, _ = stats.linregress(x, s.values)
    return sl, ic, r**2, p


def annotate(ax, series, color, unit=""):
    sl, ic, r2, p = trend(series)
    if sl is None:
        return
    s = series.dropna()
    x = np.arange(len(s))
    ax.plot(s.index, sl * x + ic, "--", color=color, alpha=0.4, lw=1.2)
    pw = sl * 7
    sig = "✓" if p and p < 0.05 else "~"
    ax.text(
        0.02,
        0.97,
        f"{sig} {pw:+.2f}{unit}/wk  R²={r2:.2f}",
        transform=ax.transAxes,
        va="top",
        fontsize=7.5,
        color=color,
        bbox=dict(boxstyle="round,pad=0.25", fc=C["card"], ec=color, alpha=0.85),
    )


def fmt_x(ax, freq="month"):
    if freq == "month":
        ax.xaxis.set_major_locator(mdates.MonthLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    else:
        ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=0, interval=2))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    plt.setp(ax.xaxis.get_majorticklabels(), rotation=28, ha="right", fontsize=7)


def scatter_line(ax, daily, col, color, label=""):
    s7 = f"{col}_7d"
    has_raw = col in daily.columns and daily[col].notna().any()
    if not has_raw:
        return False
    ax.plot(daily.index, daily[col], ".", color=color, alpha=0.2, ms=2.5)
    if s7 in daily.columns and daily[s7].notna().any():
        ax.plot(daily.index, daily[s7], color=color, lw=2.1, label=label or col)
    else:
        ax.plot(daily.index, daily[col], color=color, lw=1.5, label=label or col)
    ax.fill_between(
        daily.index,
        daily.get(s7, daily[col]).ffill(),
        alpha=0.10,
        color=color,
    )
    return True


def section_header(fig, title, sub=""):
    fig.suptitle(title, fontsize=14, fontweight="bold", color=C["text"], y=0.985)
    if sub:
        fig.text(0.5, 0.963, sub, ha="center", fontsize=8.5, color=C["sub"])


# ════════════════════════════════════════════════════════════
# SECTION 1 — RECOVERY SCORE & WATCH ULTRA 2 VITALS DASHBOARD
# ════════════════════════════════════════════════════════════


def plot_recovery_dashboard(D, out):
    S()
    fig = plt.figure(figsize=(20, 14), facecolor=C["bg"])
    section_header(
        fig,
        "APPLE WATCH ULTRA 2 — RECOVERY & VITALS DASHBOARD",
        "Composite Recovery Score · HRV · Resting HR · VO2 Max · Wrist Temperature · HR Recovery",
    )
    gs = mgridspec.GridSpec(
        3, 3, figure=fig, hspace=0.52, wspace=0.35, top=0.93, bottom=0.05
    )

    # ─ 1a: Recovery Score ─
    ax1 = fig.add_subplot(gs[0, :2])
    if "recovery_score" in D.columns and D["recovery_score"].notna().any():
        rs = D["recovery_score"].rolling(3, min_periods=1).mean()
        # Color gradient based on score
        for i in range(len(rs) - 1):
            if pd.isna(rs.iloc[i]):
                continue
            v = rs.iloc[i]
            c = C["green"] if v > 65 else C["yellow"] if v > 40 else C["red"]
            ax1.fill_between(
                rs.index[i : i + 2], rs.values[i : i + 2], alpha=0.35, color=c
            )
            ax1.plot(rs.index[i : i + 2], rs.values[i : i + 2], color=c, lw=2)
        ax1.axhline(65, color=C["green"], lw=0.8, ls="--", alpha=0.5, label="Good (65)")
        ax1.axhline(40, color=C["red"], lw=0.8, ls="--", alpha=0.5, label="Poor (40)")
        ax1.set_ylim(0, 100)
        ax1.set_ylabel("Score (0–100)")
        ax1.legend(fontsize=7, loc="lower right")
        # Annotate average
        avg = rs.mean()
        ax1.text(
            0.99,
            0.97,
            f"Avg: {avg:.0f}",
            transform=ax1.transAxes,
            ha="right",
            va="top",
            fontsize=10,
            color=C["text"],
            fontweight="bold",
        )
    else:
        ax1.text(
            0.5,
            0.5,
            "Recovery Score requires HRV + RHR + Sleep data",
            transform=ax1.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax1.set_title("Daily Recovery Score  (HRV · RHR · Sleep · Wrist Temp)")
    ax1.grid(True, alpha=0.2)
    fmt_x(ax1)

    # ─ 1b: HRV ─
    ax2 = fig.add_subplot(gs[0, 2])
    if scatter_line(ax2, D, "hrv", C["purple"], "HRV SDNN"):
        annotate(ax2, D.get("hrv_7d", D["hrv"]).dropna(), C["purple"], "ms")
    ax2.set_title("Heart Rate Variability")
    ax2.set_ylabel("ms")
    ax2.grid(True, alpha=0.2)
    ax2.legend(fontsize=7)
    fmt_x(ax2, "week")

    # ─ 1c: Resting HR ─
    ax3 = fig.add_subplot(gs[1, 0])
    if scatter_line(ax3, D, "rhr", C["red"], "Resting HR"):
        annotate(ax3, D.get("rhr_7d", D["rhr"]).dropna(), C["red"], "bpm")
    ax3.set_title("Resting Heart Rate")
    ax3.set_ylabel("bpm")
    ax3.grid(True, alpha=0.2)
    ax3.legend(fontsize=7)
    fmt_x(ax3, "week")

    # ─ 1d: VO2 Max ─
    ax4 = fig.add_subplot(gs[1, 1])
    if scatter_line(ax4, D, "vo2max", C["green"], "VO2 Max"):
        annotate(ax4, D.get("vo2max_7d", D["vo2max"]).dropna(), C["green"], "")
    ax4.set_title("VO2 Max")
    ax4.set_ylabel("mL/kg/min")
    ax4.grid(True, alpha=0.2)
    ax4.legend(fontsize=7)
    fmt_x(ax4, "week")

    # ─ 1e: Wrist Temperature (Watch Ultra 2 exclusive) ─
    ax5 = fig.add_subplot(gs[1, 2])
    if "wrist_temp_delta" in D.columns and D["wrist_temp_delta"].notna().any():
        wt = D["wrist_temp_delta"]
        colors_wt = [
            C["orange"] if v > 0.5 else C["red"] if v < -0.5 else C["green"]
            for v in wt.fillna(0)
        ]
        ax5.bar(wt.index, wt.values, width=1, color=colors_wt, alpha=0.7)
        ax5.axhline(0, color=C["sub"], lw=0.8)
        ax5.axhspan(0.5, 3, alpha=0.07, color=C["orange"], label="Elevated")
        ax5.axhspan(-3, -0.5, alpha=0.07, color=C["cyan"], label="Below avg")
        ax5.set_ylabel("°C delta from baseline")
        ax5.legend(fontsize=7)
    else:
        ax5.text(
            0.5,
            0.5,
            "Wear watch to bed\nfor wrist temp data",
            transform=ax5.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax5.set_title("Wrist Temperature Δ (Sleep)")
    ax5.grid(True, alpha=0.2)
    fmt_x(ax5, "week")

    # ─ 1f: HR Recovery (post-workout) ─
    ax6 = fig.add_subplot(gs[2, 0])
    if "hr_recovery" in D.columns and D["hr_recovery"].notna().any():
        scatter_line(ax6, D, "hr_recovery", C["teal"], "HR Recovery 1-min")
        annotate(
            ax6, D.get("hr_recovery_7d", D["hr_recovery"]).dropna(), C["teal"], "bpm"
        )
        # Reference zones
        ax6.axhspan(25, 200, alpha=0.05, color=C["green"])
        ax6.axhline(
            25, color=C["orange"], lw=0.8, ls="--", alpha=0.6, label="Min healthy"
        )
        ax6.set_ylabel("bpm drop in 1 min")
        ax6.legend(fontsize=7)
    else:
        ax6.text(
            0.5,
            0.5,
            "HR Recovery data\nnot found",
            transform=ax6.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax6.set_title("Post-Workout HR Recovery (1 min)")
    ax6.grid(True, alpha=0.2)
    fmt_x(ax6, "week")

    # ─ 1g: SpO2 ─
    ax7 = fig.add_subplot(gs[2, 1])
    if "spo2" in D.columns and D["spo2"].notna().any():
        spo2 = D["spo2"] * 100 if D["spo2"].median() < 2 else D["spo2"]
        ax7.plot(D.index, spo2, ".", color=C["cyan"], alpha=0.3, ms=2.5)
        ax7.plot(D.index, spo2.rolling(7, min_periods=2).mean(), color=C["cyan"], lw=2)
        ax7.axhspan(95, 100, alpha=0.07, color=C["green"])
        ax7.axhspan(90, 95, alpha=0.07, color=C["yellow"])
        ax7.axhspan(0, 90, alpha=0.07, color=C["red"])
        ax7.set_ylabel("SpO2 %")
        ax7.set_ylim(88, 101)
    else:
        ax7.text(
            0.5,
            0.5,
            "No SpO2 data",
            transform=ax7.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax7.set_title("Blood Oxygen (SpO2)")
    ax7.grid(True, alpha=0.2)
    fmt_x(ax7, "week")

    # ─ 1h: Noise exposure ─
    ax8 = fig.add_subplot(gs[2, 2])
    if "noise_db" in D.columns and D["noise_db"].notna().any():
        ax8.fill_between(D.index, D["noise_db"], alpha=0.2, color=C["orange"])
        ax8.plot(D.index, D["noise_db"], color=C["orange"], lw=1.5)
        ax8.axhline(70, color=C["yellow"], lw=1, ls="--", alpha=0.8, label="Safe <70dB")
        ax8.axhline(80, color=C["red"], lw=1, ls="--", alpha=0.8, label="Risk >80dB")
        ax8.set_ylabel("dB")
        ax8.legend(fontsize=7)
    else:
        ax8.text(
            0.5,
            0.5,
            "No noise data",
            transform=ax8.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax8.set_title("Environmental Noise Exposure")
    ax8.grid(True, alpha=0.2)
    fmt_x(ax8, "week")

    path = os.path.join(out, "s01_recovery_dashboard.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=C["bg"])
    plt.close()
    print("   ✅ Section 1 saved")
    return path


# ════════════════════════════════════════════════════════════
# SECTION 2 — SLEEP ARCHITECTURE (Watch Ultra 2)
# ════════════════════════════════════════════════════════════


def plot_sleep(D, sleep_df, out):
    S()
    fig = plt.figure(figsize=(20, 14), facecolor=C["bg"])
    section_header(
        fig,
        "SLEEP ARCHITECTURE  (Apple Watch Ultra 2)",
        "REM · Core · Deep · Awake · Efficiency · Wrist Temperature correlation",
    )
    gs = mgridspec.GridSpec(
        3, 3, figure=fig, hspace=0.55, wspace=0.35, top=0.93, bottom=0.05
    )

    sleep_cols = ["sleep_rem_min", "sleep_core_min", "sleep_deep_min"]
    has_sleep = any(c in D.columns and D[c].notna().any() for c in sleep_cols)

    # ─ 2a: Stacked sleep stages over time ─
    ax1 = fig.add_subplot(gs[0, :2])
    if has_sleep:
        resamp = (
            D[sleep_cols + ["sleep_awake_min"]]
            .resample("W-MON")
            .mean(numeric_only=True)
            .dropna(how="all")
        )
        stage_colors = [
            C["sleep_deep"],
            C["sleep_core"],
            C["sleep_rem"],
            C["sleep_awake"],
        ]
        stage_labels = ["Deep", "Core", "REM", "Awake"]
        stage_data = [
            resamp.get("sleep_deep_min", pd.Series(0, index=resamp.index)),
            resamp.get("sleep_core_min", pd.Series(0, index=resamp.index)),
            resamp.get("sleep_rem_min", pd.Series(0, index=resamp.index)),
            resamp.get("sleep_awake_min", pd.Series(0, index=resamp.index)),
        ]
        bottom = np.zeros(len(resamp))
        for sd, sc, sl in zip(stage_data, stage_colors, stage_labels):
            vals = sd.fillna(0).values / 60  # hours
            ax1.bar(
                resamp.index,
                vals,
                bottom=bottom / 60,
                width=5,
                color=sc,
                alpha=0.85,
                label=sl,
                edgecolor=C["bg"],
            )
            bottom += sd.fillna(0).values
        ax1.axhline(7, color=C["sub"], lw=0.8, ls="--", label="7h goal")
        ax1.axhline(8, color=C["green"], lw=0.8, ls="--", alpha=0.5, label="8h ideal")
        ax1.set_ylabel("Hours")
        ax1.set_title("Weekly Sleep Stages (Stacked)")
        ax1.legend(ncol=5, fontsize=7, loc="upper left")
        ax1.grid(True, alpha=0.2, axis="y")
    else:
        ax1.text(
            0.5,
            0.5,
            "No sleep stage data found.\nWear watch to bed with Sleep tracking enabled.",
            transform=ax1.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
            fontsize=11,
        )
        ax1.axis("off")
    fmt_x(ax1)

    # ─ 2b: Average stage breakdown (pie) ─
    ax2 = fig.add_subplot(gs[0, 2])
    if has_sleep:
        avgs = {
            "Deep": D.get("sleep_deep_min", pd.Series()).mean(),
            "Core": D.get("sleep_core_min", pd.Series()).mean(),
            "REM": D.get("sleep_rem_min", pd.Series()).mean(),
            "Awake": D.get("sleep_awake_min", pd.Series(dtype=float)).fillna(0).mean(),
        }
        avgs = {k: v for k, v in avgs.items() if not np.isnan(v) and v > 0}
        if avgs:
            cols = [C["sleep_deep"], C["sleep_core"], C["sleep_rem"], C["sleep_awake"]][
                : len(avgs)
            ]
            ax2.pie(
                list(avgs.values()),
                labels=list(avgs.keys()),
                autopct=lambda p: f"{p:.0f}%",
                colors=cols,
                startangle=90,
                textprops={"color": C["text"], "fontsize": 8.5},
                wedgeprops={"edgecolor": C["bg"], "linewidth": 1.5},
            )
    ax2.set_title("Average Stage Distribution")

    # ─ 2c: REM trend ─
    ax3 = fig.add_subplot(gs[1, 0])
    if "sleep_rem_min" in D.columns and D["sleep_rem_min"].notna().any():
        scatter_line(ax3, D, "sleep_rem_min", C["sleep_rem"], "REM")
        annotate(
            ax3,
            D.get("sleep_rem_min_7d", D["sleep_rem_min"]).dropna(),
            C["sleep_rem"],
            "min",
        )
        ax3.axhline(
            90, color=C["yellow"], lw=0.8, ls="--", alpha=0.6, label="90min optimal"
        )
        ax3.set_ylabel("Minutes")
        ax3.legend(fontsize=7)
    ax3.set_title("REM Sleep")
    ax3.grid(True, alpha=0.2)
    fmt_x(ax3, "week")

    # ─ 2d: Deep sleep trend ─
    ax4 = fig.add_subplot(gs[1, 1])
    if "sleep_deep_min" in D.columns and D["sleep_deep_min"].notna().any():
        scatter_line(ax4, D, "sleep_deep_min", C["sleep_deep"], "Deep Sleep")
        annotate(
            ax4,
            D.get("sleep_deep_min_7d", D["sleep_deep_min"]).dropna(),
            C["sleep_deep"],
            "min",
        )
        ax4.axhline(
            60, color=C["yellow"], lw=0.8, ls="--", alpha=0.6, label="60min optimal"
        )
        ax4.set_ylabel("Minutes")
        ax4.legend(fontsize=7)
    ax4.set_title("Deep Sleep")
    ax4.grid(True, alpha=0.2)
    fmt_x(ax4, "week")

    # ─ 2e: Sleep efficiency ─
    ax5 = fig.add_subplot(gs[1, 2])
    if "sleep_efficiency" in D.columns and D["sleep_efficiency"].notna().any():
        eff = D["sleep_efficiency"]
        colors_eff = [
            C["green"] if v > 85 else C["yellow"] if v > 75 else C["red"]
            for v in eff.fillna(0)
        ]
        ax5.bar(eff.index, eff.values, width=1, color=colors_eff, alpha=0.7)
        ax5.axhline(85, color=C["green"], lw=1, ls="--", label="Good >85%")
        ax5.set_ylabel("%")
        ax5.legend(fontsize=7)
        ax5.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    else:
        ax5.text(
            0.5,
            0.5,
            "Need InBed + sleep stage data\nfor efficiency calculation",
            transform=ax5.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax5.set_title("Sleep Efficiency")
    ax5.grid(True, alpha=0.2)
    fmt_x(ax5, "week")

    # ─ 2f: Total sleep trend ─
    ax6 = fig.add_subplot(gs[2, 0])
    if "sleep_total_min" in D.columns and D["sleep_total_min"].notna().any():
        tot_h = D["sleep_total_min"] / 60
        tot_h7 = D.get("sleep_total_min_7d", D["sleep_total_min"]) / 60
        ax6.fill_between(D.index, tot_h7, alpha=0.15, color=C["accent"])
        ax6.plot(D.index, tot_h, ".", color=C["accent"], alpha=0.25, ms=2.5)
        ax6.plot(D.index, tot_h7, color=C["accent"], lw=2)
        ax6.axhline(7, color=C["yellow"], lw=0.8, ls="--", label="7h goal")
        ax6.axhline(8, color=C["green"], lw=0.8, ls="--", alpha=0.6, label="8h ideal")
        ax6.set_ylabel("Hours")
        ax6.legend(fontsize=7)
    ax6.set_title("Total Sleep Duration")
    ax6.grid(True, alpha=0.2)
    fmt_x(ax6, "week")

    # ─ 2g: Sleep vs HRV correlation ─
    ax7 = fig.add_subplot(gs[2, 1])
    if "sleep_total_min" in D.columns and "hrv" in D.columns:
        mg = D[["sleep_total_min", "hrv"]].dropna()
        if len(mg) >= 5:
            ax7.scatter(
                mg["sleep_total_min"] / 60,
                mg["hrv"],
                color=C["purple"],
                alpha=0.5,
                s=20,
            )
            m, b, r, p, _ = stats.linregress(mg["sleep_total_min"], mg["hrv"])
            xl = np.linspace(
                mg["sleep_total_min"].min(), mg["sleep_total_min"].max(), 100
            )
            ax7.plot(xl / 60, m * xl + b, "--", color=C["green"], lw=1.5)
            ax7.set_xlabel("Sleep (hours)")
            ax7.set_ylabel("HRV (ms)")
            ax7.text(
                0.05,
                0.95,
                f"r={r:.2f}, p={'<.001' if p < 0.001 else f'{p:.3f}'}",
                transform=ax7.transAxes,
                color=C["green"],
                fontsize=8,
            )
    else:
        ax7.text(
            0.5,
            0.5,
            "Need sleep + HRV data",
            transform=ax7.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax7.set_title("Sleep Duration vs HRV")
    ax7.grid(True, alpha=0.2)

    # ─ 2h: Sleep stage heatmap by weekday ─
    ax8 = fig.add_subplot(gs[2, 2])
    if has_sleep and not sleep_df.empty:
        sd = sleep_df.copy()
        sd["weekday"] = sd["date"].dt.day_name()
        heat = sd[sd["stage"].isin(["rem", "deep", "core"])].pivot_table(
            index="weekday", columns="stage", values="duration_min", aggfunc="mean"
        )
        day_order = [
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
            "Sunday",
        ]
        heat = heat.reindex([d for d in day_order if d in heat.index])
        if not heat.empty:
            cmap = LinearSegmentedColormap.from_list("sleep", [C["panel"], C["purple"]])
            sns.heatmap(
                heat,
                ax=ax8,
                cmap=cmap,
                linewidths=0.4,
                linecolor=C["bg"],
                annot=True,
                fmt=".0f",
                annot_kws={"size": 8},
                cbar_kws={"label": "avg min"},
            )
            ax8.tick_params(colors=C["sub"], labelsize=7.5)
    ax8.set_title("Sleep Stages by Weekday (avg min)")
    ax8.set_ylabel("")

    path = os.path.join(out, "s02_sleep.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=C["bg"])
    plt.close()
    print("   ✅ Section 2 saved")
    return path


# ════════════════════════════════════════════════════════════
# SECTION 3 — TRAINING LOAD & ACWR
# ════════════════════════════════════════════════════════════


def plot_training_load(D, workout_df, out):
    S()
    fig = plt.figure(figsize=(20, 13), facecolor=C["bg"])
    section_header(
        fig,
        "TRAINING LOAD & PERIODIZATION",
        "ACWR · Acute/Chronic Workload · Activity Rings · Caloric Output · Load Trend",
    )
    gs = mgridspec.GridSpec(
        3, 3, figure=fig, hspace=0.52, wspace=0.35, top=0.93, bottom=0.05
    )

    # ─ 3a: ACWR ribbon ─
    ax1 = fig.add_subplot(gs[0, :])
    has_acwr = "acwr" in D.columns and D["acwr"].notna().any()
    if has_acwr:
        acwr = D["acwr"].clip(0, 2.5)
        ax1_twin = ax1.twinx()
        # Background zones
        ax1.axhspan(0.8, 1.3, alpha=0.08, color=C["green"], label="Optimal zone")
        ax1.axhspan(1.3, 2.5, alpha=0.08, color=C["red"], label="Overreach risk")
        ax1.axhspan(0, 0.8, alpha=0.06, color=C["yellow"], label="Undertraining")
        # Acute & chronic loads
        ax1_twin.fill_between(
            D.index, D.get("acwr_acute", 0), alpha=0.25, color=C["accent"]
        )
        ax1_twin.plot(
            D.index,
            D.get("acwr_acute", D.index.map(lambda _: np.nan)),
            color=C["accent"],
            lw=1.5,
            label="Acute (7d)",
        )
        ax1_twin.plot(
            D.index,
            D.get("acwr_chronic", D.index.map(lambda _: np.nan)),
            color=C["orange"],
            lw=2,
            label="Chronic (28d)",
        )
        ax1_twin.set_ylabel("Avg Daily Cal", color=C["sub"])
        ax1_twin.tick_params(colors=C["sub"])
        # ACWR line
        ax1.plot(D.index, acwr, color=C["yellow"], lw=2.5, label="ACWR ratio", zorder=5)
        ax1.axhline(1.0, color=C["sub"], lw=0.8, ls=":")
        ax1.set_ylabel("ACWR Ratio", color=C["yellow"])
        ax1.set_ylim(0, 2.5)
        h1, l1 = ax1.get_legend_handles_labels()
        h2, l2 = ax1_twin.get_legend_handles_labels()
        ax1.legend(h1 + h2, l1 + l2, ncol=5, fontsize=7, loc="upper left")
    else:
        ax1.text(
            0.5,
            0.5,
            "Insufficient workout data for ACWR (need 28+ days)",
            transform=ax1.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax1.set_title("Acute:Chronic Workload Ratio (ACWR)  —  Injury Risk Proxy")
    ax1.grid(True, alpha=0.2)
    fmt_x(ax1)

    # ─ 3b: Weekly active calories ─
    ax2 = fig.add_subplot(gs[1, 0])
    if "active_cal" in D.columns and D["active_cal"].notna().any():
        wkly = D["active_cal"].resample("W-MON").sum()
        ax2.bar(
            wkly.index,
            wkly.values,
            width=5,
            color=C["orange"],
            alpha=0.8,
            edgecolor=C["bg"],
        )
        ax2.axhline(
            wkly.mean(),
            color=C["yellow"],
            lw=1.5,
            ls="--",
            label=f"Avg {wkly.mean():.0f}",
        )
        ax2.set_ylabel("Cal/week")
        ax2.legend(fontsize=7)
    ax2.set_title("Weekly Active Calories")
    ax2.grid(True, alpha=0.2, axis="y")
    fmt_x(ax2)

    # ─ 3c: Steps ─
    ax3 = fig.add_subplot(gs[1, 1])
    if "steps" in D.columns and D["steps"].notna().any():
        wkly_s = D["steps"].resample("W-MON").sum() / 7
        ax3.bar(
            wkly_s.index,
            wkly_s.values,
            width=5,
            color=C["teal"],
            alpha=0.8,
            edgecolor=C["bg"],
        )
        ax3.axhline(10000, color=C["yellow"], lw=1.5, ls="--", label="10k goal")
        ax3.yaxis.set_major_formatter(
            plt.FuncFormatter(lambda x, _: f"{x / 1000:.0f}k")
        )
        ax3.set_ylabel("Steps/day (weekly avg)")
        ax3.legend(fontsize=7)
    ax3.set_title("Daily Steps (Weekly Avg)")
    ax3.grid(True, alpha=0.2, axis="y")
    fmt_x(ax3)

    # ─ 3d: Exercise minutes trend ─
    ax4 = fig.add_subplot(gs[1, 2])
    if "exercise_min" in D.columns and D["exercise_min"].notna().any():
        wkly_ex = D["exercise_min"].resample("W-MON").sum()
        ax4.bar(
            wkly_ex.index,
            wkly_ex.values,
            width=5,
            color=C["green"],
            alpha=0.8,
            edgecolor=C["bg"],
        )
        ax4.axhline(150, color=C["yellow"], lw=1.5, ls="--", label="WHO 150min/wk")
        ax4.set_ylabel("Minutes")
        ax4.legend(fontsize=7)
    ax4.set_title("Weekly Exercise Minutes")
    ax4.grid(True, alpha=0.2, axis="y")
    fmt_x(ax4)

    # ─ 3e: Workout type weekly heatmap ─
    ax5 = fig.add_subplot(gs[2, :2])
    if not workout_df.empty:
        wdf = workout_df.copy()
        wdf["week"] = wdf["date"].dt.to_period("W").apply(lambda r: r.start_time)
        wdf["weekday"] = wdf["date"].dt.day_name()
        top_types = wdf["type"].value_counts().head(6).index
        wdf["type_group"] = wdf["type"].apply(
            lambda x: x if x in top_types else "Other"
        )
        heat = wdf.pivot_table(
            index="week",
            columns="type_group",
            values="duration_min",
            aggfunc="sum",
            fill_value=0,
        )
        cmap = LinearSegmentedColormap.from_list("load", [C["panel"], C["accent"]])
        sns.heatmap(
            heat.T,
            ax=ax5,
            cmap=cmap,
            linewidths=0.3,
            linecolor=C["bg"],
            annot=True,
            fmt=".0f",
            annot_kws={"size": 6.5},
            cbar_kws={"label": "Minutes"},
        )
        ax5.set_xlabel("Week")
        ax5.set_ylabel("")
        ax5.tick_params(colors=C["sub"], labelsize=7)
    ax5.set_title("Weekly Workout Minutes by Type")

    # ─ 3f: Consistency ring fill ─
    ax6 = fig.add_subplot(gs[2, 2])
    if not workout_df.empty:
        # How many days per week had a workout?
        wdf = workout_df.copy()
        wdf["week"] = wdf["date"].dt.to_period("W").apply(lambda r: r.start_time)
        wdf["day"] = wdf["date"].dt.normalize()
        days_per_week = wdf.groupby("week")["day"].nunique()
        colors_c = [
            C["green"] if v >= 4 else C["yellow"] if v >= 2 else C["red"]
            for v in days_per_week
        ]
        ax6.bar(
            days_per_week.index,
            days_per_week.values,
            width=5,
            color=colors_c,
            alpha=0.85,
            edgecolor=C["bg"],
        )
        ax6.axhline(4, color=C["green"], lw=1, ls="--", label="4d/wk goal")
        ax6.set_ylabel("Active days/week")
        ax6.legend(fontsize=7)
        ax6.set_ylim(0, 7)
    ax6.set_title("Workout Days per Week")
    ax6.grid(True, alpha=0.2, axis="y")
    fmt_x(ax6)

    path = os.path.join(out, "s03_training_load.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=C["bg"])
    plt.close()
    print("   ✅ Section 3 saved")
    return path


# ════════════════════════════════════════════════════════════
# SECTION 4 — BODY COMPOSITION (Withings)
# ════════════════════════════════════════════════════════════


def plot_body_composition(D, out):
    S()
    fig = plt.figure(figsize=(20, 13), facecolor=C["bg"])
    section_header(
        fig,
        "BODY COMPOSITION (Withings Scale + Apple Health)",
        "Weight · Lean Mass · Body Fat · BMI · Segmental Muscle · Visceral Fat",
    )
    gs = mgridspec.GridSpec(
        3, 3, figure=fig, hspace=0.52, wspace=0.35, top=0.93, bottom=0.05
    )

    # ─ 4a: Weight + Lean Mass ─
    ax1 = fig.add_subplot(gs[0, :2])
    scatter_line(ax1, D, "weight_kg", C["accent"], "Body Weight (7d)")
    scatter_line(ax1, D, "lean_mass_kg", C["green"], "Lean Mass (7d)")
    if "lean_mass_kg_7d" in D.columns:
        annotate(ax1, D["lean_mass_kg_7d"].dropna(), C["green"], "kg")
    ax1.set_ylabel("kg")
    ax1.legend(ncol=2, fontsize=7)
    ax1.grid(True, alpha=0.2)
    ax1.set_title("Body Weight & Lean Mass")
    fmt_x(ax1)

    # ─ 4b: Body Fat % ─
    ax2 = fig.add_subplot(gs[0, 2])
    if "body_fat_pct" in D.columns and D["body_fat_pct"].notna().any():
        bf = D["body_fat_pct"] * 100
        bf7 = D.get("body_fat_pct_7d", D["body_fat_pct"]) * 100
        ax2.plot(D.index, bf, ".", color=C["orange"], alpha=0.2, ms=2.5)
        ax2.plot(D.index, bf7, color=C["orange"], lw=2)
        ax2.fill_between(D.index, bf7, alpha=0.12, color=C["orange"])
        annotate(ax2, bf7.dropna(), C["orange"], "%")
        ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.1f}%"))
    ax2.set_title("Body Fat %")
    ax2.grid(True, alpha=0.2)
    fmt_x(ax2, "week")

    # ─ 4c: Monthly lean mass Δ bars ─
    ax3 = fig.add_subplot(gs[1, :2])
    if "lean_mass_kg" in D.columns:
        ml = D["lean_mass_kg"].resample("ME").mean().dropna()
        md = ml.diff().dropna()
        colors = [C["green"] if v >= 0 else C["red"] for v in md]
        ax3.bar(
            md.index, md.values, width=22, color=colors, alpha=0.85, edgecolor=C["bg"]
        )
        ax3.axhline(0, color=C["sub"], lw=0.8, ls="--")
        for idx, v in md.items():
            ax3.text(
                idx,
                v + (0.03 if v >= 0 else -0.09),
                f"{v:+.2f}",
                ha="center",
                fontsize=7.5,
                color=C["text"],
            )
        ax3.set_ylabel("Δ kg")
        ax3.set_title("Monthly Lean Mass Change")
    ax3.grid(True, alpha=0.2, axis="y")
    fmt_x(ax3)

    # ─ 4d: Segmental muscle latest snapshot ─
    ax4 = fig.add_subplot(gs[1, 2])
    seg_cols = {
        "seg_muscle_l_arm": "Left Arm",
        "seg_muscle_r_arm": "Right Arm",
        "seg_muscle_trunk": "Trunk",
        "seg_muscle_l_leg": "Left Leg",
        "seg_muscle_r_leg": "Right Leg",
    }
    seg_vals, seg_labels, seg_colors = [], [], []
    color_list = [C["accent"], C["teal"], C["green"], C["purple"], C["pink"]]
    for col, (label, color) in zip(seg_cols.keys(), zip(seg_cols.values(), color_list)):
        s = D.get(col, pd.Series()).dropna()
        if len(s):
            seg_vals.append(s.iloc[-1])
            seg_labels.append(label)
            seg_colors.append(color)
    if seg_vals:
        ax4.barh(seg_labels, seg_vals, color=seg_colors, alpha=0.85, edgecolor=C["bg"])
        for i, v in enumerate(seg_vals):
            ax4.text(
                v + 0.02, i, f"{v:.2f}kg", va="center", fontsize=8, color=C["text"]
            )
        ax4.set_xlabel("kg")
    else:
        ax4.text(
            0.5,
            0.5,
            "No segmental data",
            transform=ax4.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax4.set_title("Latest Muscle by Segment")
    ax4.grid(True, alpha=0.2, axis="x")

    # ─ 4e: Visceral fat + bone mass ─
    ax5 = fig.add_subplot(gs[2, 0])
    has_vf = "visceral_fat" in D.columns and D["visceral_fat"].notna().any()
    if has_vf:
        scatter_line(ax5, D, "visceral_fat", C["red"], "Visceral Fat")
        ax5.axhspan(0, 12, alpha=0.07, color=C["green"])
        ax5.axhspan(12, 50, alpha=0.07, color=C["red"])
        ax5.text(
            0.98,
            0.06,
            "<12 Healthy",
            transform=ax5.transAxes,
            ha="right",
            fontsize=7,
            color=C["green"],
        )
    else:
        ax5.text(
            0.5,
            0.5,
            "No visceral fat data",
            transform=ax5.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax5.set_title("Visceral Fat Index")
    ax5.grid(True, alpha=0.2)
    fmt_x(ax5, "week")

    ax6 = fig.add_subplot(gs[2, 1])
    if "bone_mass_kg" in D.columns and D["bone_mass_kg"].notna().any():
        scatter_line(ax6, D, "bone_mass_kg", C["yellow"], "Bone Mass")
        annotate(
            ax6, D.get("bone_mass_kg_7d", D["bone_mass_kg"]).dropna(), C["yellow"], "kg"
        )
        ax6.set_ylabel("kg")
    else:
        ax6.text(
            0.5,
            0.5,
            "No bone mass data",
            transform=ax6.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax6.set_title("Bone Mass")
    ax6.grid(True, alpha=0.2)
    fmt_x(ax6, "week")

    # ─ 4f: Body water ─
    ax7 = fig.add_subplot(gs[2, 2])
    if "water_pct" in D.columns and D["water_pct"].notna().any():
        wt = D["water_pct"] * 100
        wt7 = D.get("water_pct_7d", D["water_pct"]) * 100
        ax7.plot(D.index, wt, ".", color=C["cyan"], alpha=0.25, ms=2.5)
        ax7.plot(D.index, wt7, color=C["cyan"], lw=2)
        ax7.fill_between(D.index, wt7, alpha=0.12, color=C["cyan"])
        ax7.axhspan(45, 60, alpha=0.07, color=C["green"])
        ax7.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
        ax7.text(
            0.98,
            0.92,
            "45–60% optimal",
            transform=ax7.transAxes,
            ha="right",
            fontsize=7,
            color=C["green"],
        )
    else:
        ax7.text(
            0.5,
            0.5,
            "No hydration data",
            transform=ax7.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax7.set_title("Body Hydration %")
    ax7.grid(True, alpha=0.2)
    fmt_x(ax7, "week")

    path = os.path.join(out, "s04_body_composition.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=C["bg"])
    plt.close()
    print("   ✅ Section 4 saved")
    return path


# ════════════════════════════════════════════════════════════
# SECTION 5 — FITBOD STRENGTH PROGRESSION
# ════════════════════════════════════════════════════════════


def plot_strength(fitbod_df, out):
    S()
    fig = plt.figure(figsize=(20, 16), facecolor=C["bg"])
    section_header(
        fig,
        "FITBOD STRENGTH PROGRESSION",
        "Estimated 1RM · Progressive Overload · Volume by Muscle Group · PRs",
    )
    gs = mgridspec.GridSpec(
        4, 3, figure=fig, hspace=0.58, wspace=0.38, top=0.93, bottom=0.04
    )

    if fitbod_df is None or fitbod_df.empty:
        ax = fig.add_subplot(gs[:, :])
        ax.text(
            0.5,
            0.5,
            "No Fitbod data.\nRun with --fitbod fitbod_export.csv",
            transform=ax.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
            fontsize=14,
        )
        ax.axis("off")
        path = os.path.join(out, "s05_strength.png")
        plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=C["bg"])
        plt.close()
        return path

    df = fitbod_df.copy()
    df["day"] = df["date"].dt.normalize()
    df["week"] = df["date"].dt.to_period("W").apply(lambda r: r.start_time)
    colors = [C["accent"], C["green"], C["orange"], C["purple"], C["teal"], C["pink"]]

    top_ex = (
        df.groupby("exercise")["volume_kg"]
        .sum()
        .sort_values(ascending=False)
        .head(6)
        .index.tolist()
    )

    # ─ 5a: e1RM trend for top 4 exercises ─
    ax1 = fig.add_subplot(gs[0, :2])
    for i, ex in enumerate(top_ex[:4]):
        sub = (
            df[df["exercise"] == ex]
            .groupby("day")["e1rm"]
            .max()
            .reset_index()
            .sort_values("day")
        )
        if len(sub) > 2:
            # smooth
            y = (
                savgol_filter(
                    sub["e1rm"].values,
                    min(7, len(sub) if len(sub) % 2 == 1 else len(sub) - 1),
                    2,
                )
                if len(sub) > 6
                else sub["e1rm"].values
            )
            ax1.plot(
                sub["day"], y, "o-", color=colors[i], lw=2, ms=3.5, label=ex, alpha=0.9
            )
            # mini trend annotation per exercise
            sl, ic, r2, p = trend(pd.Series(sub["e1rm"].values))
            if sl:
                pw = sl * 7
                ax1.annotate(
                    f"{pw:+.1f}kg/wk",
                    xy=(sub["day"].iloc[-1], y[-1]),
                    xytext=(8, 0),
                    textcoords="offset points",
                    fontsize=7,
                    color=colors[i],
                    va="center",
                )
    ax1.set_title("Estimated 1RM Progression (Epley Formula)  —  Top 4 Exercises")
    ax1.set_ylabel("e1RM (kg)")
    ax1.legend(ncol=2, fontsize=7)
    ax1.grid(True, alpha=0.2)
    fmt_x(ax1)

    # ─ 5b: Volume by exercise ─
    ax2 = fig.add_subplot(gs[0, 2])
    vol_ex = (
        df.groupby(["exercise", "muscle_group"])["volume_kg"]
        .sum()
        .reset_index()
        .sort_values("volume_kg", ascending=False)
        .head(10)
    )
    bar_colors_ex = [MUSCLE_COLORS_MAP.get(m, C["sub"]) for m in vol_ex["muscle_group"]]
    bars = ax2.barh(
        vol_ex["exercise"],
        vol_ex["volume_kg"] / 1000,
        color=bar_colors_ex,
        alpha=0.85,
        edgecolor=C["bg"],
    )
    for bar, v, mg in zip(bars, vol_ex["volume_kg"] / 1000, vol_ex["muscle_group"]):
        ax2.text(
            v + 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{v:.1f}t",
            va="center",
            fontsize=7,
            color=C["text"],
        )
    # Muscle group legend
    seen_mg = {}
    for mg, col in zip(vol_ex["muscle_group"], bar_colors_ex):
        if mg not in seen_mg:
            seen_mg[mg] = mpatches.Patch(color=col, label=mg)
    ax2.legend(handles=list(seen_mg.values()), fontsize=6, loc="lower right")
    ax2.set_xlabel("Volume (tonnes)")
    ax2.set_title("Volume by Exercise (Top 10, colored by muscle)")
    ax2.invert_yaxis()
    ax2.grid(True, alpha=0.2, axis="x")

    # ─ 5c: Weekly volume by muscle group ─────────────────────────────────────
    # Uses the pre-computed df["muscle_group"] column (set in parse_fitbod).
    # Every exercise is classified via classify_exercise() — longest-keyword-wins.
    ax3 = fig.add_subplot(gs[1, :2])
    if "muscle_group" in df.columns:
        # Aggregate by week × muscle_group directly — no per-row loop needed
        mg_week = df.groupby(["week", "muscle_group"])["volume_kg"].sum().reset_index()
        pivot = mg_week.pivot_table(
            index="week",
            columns="muscle_group",
            values="volume_kg",
            aggfunc="sum",
            fill_value=0,
        )
        # Sort columns by canonical chart order, put any extras at end
        ordered_cols = [m for m in MUSCLE_CHART_ORDER if m in pivot.columns]
        extra_cols = [m for m in pivot.columns if m not in MUSCLE_CHART_ORDER]
        pivot = pivot[ordered_cols + extra_cols]
        # Drop "Other" if it's tiny (< 1% of total volume)
        if "Other" in pivot.columns:
            other_pct = pivot["Other"].sum() / max(pivot.values.sum(), 1)
            if other_pct < 0.01:
                pivot = pivot.drop(columns=["Other"])
        bot = np.zeros(len(pivot))
        for col in pivot.columns:
            bar_color = MUSCLE_COLORS_MAP.get(col, C["sub"])
            ax3.bar(
                pivot.index,
                pivot[col].values / 1000,
                bottom=bot / 1000,
                width=5,
                label=col,
                color=bar_color,
                alpha=0.88,
                edgecolor=C["bg"],
            )
            bot += pivot[col].values
        ax3.set_ylabel("Volume (tonnes)")
        ax3.legend(ncol=4, fontsize=7, loc="upper left")
    ax3.set_title("Weekly Volume by Muscle Group")
    ax3.grid(True, alpha=0.2, axis="y")
    fmt_x(ax3)

    # ─ 5d: Progressive overload — max weight per exercise ─
    ax4 = fig.add_subplot(gs[1, 2])
    for i, ex in enumerate(top_ex[:4]):
        sub = df[df["exercise"] == ex].groupby("day")["weight_kg"].max().reset_index()
        ax4.plot(
            sub["day"],
            sub["weight_kg"],
            "o-",
            color=colors[i],
            lw=1.5,
            ms=3,
            label=ex[:18],
            alpha=0.85,
        )
    ax4.set_title("Max Weight Progression")
    ax4.set_ylabel("kg")
    ax4.legend(fontsize=6)
    ax4.grid(True, alpha=0.2)
    fmt_x(ax4, "week")

    # ─ 5e: Training frequency heatmap ─
    ax5 = fig.add_subplot(gs[2, 0])
    df["hour"] = df["date"].dt.hour
    df["weekday"] = df["date"].dt.day_name()
    heat = df.groupby(["weekday", "hour"])["volume_kg"].sum().unstack(fill_value=0)
    day_order = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]
    heat = heat.reindex([d for d in day_order if d in heat.index])
    cmap = LinearSegmentedColormap.from_list("load", [C["panel"], C["accent"]])
    sns.heatmap(
        heat,
        ax=ax5,
        cmap=cmap,
        linewidths=0.3,
        linecolor=C["bg"],
        annot=False,
        cbar_kws={"label": "Vol kg"},
        cbar=False,
    )
    ax5.set_title("Training: Day × Hour")
    ax5.set_xlabel("Hour")
    ax5.set_ylabel("")
    ax5.tick_params(colors=C["sub"], labelsize=7)

    # ─ 5f: Reps distribution ─
    ax6 = fig.add_subplot(gs[2, 1])
    ax6.hist(
        df["reps"].clip(1, 25),
        bins=24,
        color=C["purple"],
        alpha=0.85,
        edgecolor=C["bg"],
    )
    ax6.axvline(
        df["reps"].median(),
        color=C["yellow"],
        lw=2,
        ls="--",
        label=f"Median: {df['reps'].median():.0f}",
    )
    ax6.axvspan(6, 12, alpha=0.07, color=C["green"], label="Hypertrophy zone")
    ax6.set_xlabel("Reps")
    ax6.set_ylabel("Count")
    ax6.legend(fontsize=7)
    ax6.set_title("Reps Distribution")
    ax6.grid(True, alpha=0.2, axis="y")

    # ─ 5g: Muscle group balance — total volume donut ─────────────────────────
    ax7 = fig.add_subplot(gs[2, 2])
    mg_total = (
        df.groupby("muscle_group")["volume_kg"].sum().sort_values(ascending=False)
    )
    if len(mg_total) >= 2:
        # Use canonical ordering and colors
        labels = [m for m in MUSCLE_CHART_ORDER if m in mg_total.index]
        other_m = [m for m in mg_total.index if m not in MUSCLE_CHART_ORDER]
        labels = labels + other_m
        sizes = [mg_total[m] for m in labels]
        pie_colors = [MUSCLE_COLORS_MAP.get(m, C["sub"]) for m in labels]
        wedges, texts, autotexts = ax7.pie(
            sizes,
            labels=labels,
            colors=pie_colors,
            autopct=lambda p: f"{p:.0f}%" if p > 4 else "",
            startangle=90,
            wedgeprops={"edgecolor": C["bg"], "linewidth": 1.5},
            textprops={"color": C["text"], "fontsize": 7},
            pctdistance=0.75,
        )
        for at in autotexts:
            at.set_fontsize(7)
            at.set_color(C["bg"])
            at.set_fontweight("bold")
        # Draw a white circle in the center for donut effect
        centre = plt.Circle((0, 0), 0.45, color=C["panel"])
        ax7.add_patch(centre)
        # Total tonnage label in the center
        total_t = mg_total.sum() / 1000
        ax7.text(
            0,
            0,
            f"{total_t:.0f}t\ntotal",
            ha="center",
            va="center",
            fontsize=9,
            fontweight="bold",
            color=C["text"],
        )
    else:
        ax7.text(
            0.5,
            0.5,
            "Insufficient data",
            transform=ax7.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax7.set_title("Volume Distribution by Muscle Group")

    # ─ 5h: PRs table ─
    ax8 = fig.add_subplot(gs[3, :])
    ax8.axis("off")
    ax8.text(
        0.5,
        0.97,
        "TOP PERSONAL RECORDS (Estimated 1RM)",
        transform=ax8.transAxes,
        ha="center",
        fontsize=10,
        fontweight="bold",
        color=C["accent"],
    )
    # Build PRs with muscle group
    prs_df = (
        df.groupby(["exercise", "muscle_group"])["e1rm"]
        .max()
        .reset_index()
        .sort_values("e1rm", ascending=False)
        .head(15)
    )
    cols_table = 3
    n_per_col = (len(prs_df) + cols_table - 1) // cols_table
    for ci in range(cols_table):
        chunk = prs_df.iloc[ci * n_per_col : (ci + 1) * n_per_col]
        x_start = ci / cols_table + 0.02
        y = 0.84
        for rank_offset, (_, pr_row) in enumerate(chunk.iterrows()):
            rank = ci * n_per_col + rank_offset + 1
            ex = pr_row["exercise"]
            rm = pr_row["e1rm"]
            mg = pr_row["muscle_group"]
            mg_color = MUSCLE_COLORS_MAP.get(mg, C["sub"])
            ax8.text(
                x_start,
                y,
                f"{rank}.",
                transform=ax8.transAxes,
                fontsize=8,
                color=C["sub"],
            )
            ax8.text(
                x_start + 0.025,
                y,
                f"{ex[:28]}",
                transform=ax8.transAxes,
                fontsize=8,
                color=C["text"],
            )
            ax8.text(
                x_start + 0.25,
                y,
                f"{rm:.1f} kg",
                transform=ax8.transAxes,
                fontsize=8,
                color=C["green"],
                fontweight="bold",
            )
            ax8.text(
                x_start + 0.30,
                y,
                f"[{mg}]",
                transform=ax8.transAxes,
                fontsize=7,
                color=mg_color,
            )
            y -= 0.11

    path = os.path.join(out, "s05_strength.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=C["bg"])
    plt.close()
    print("   ✅ Section 5 saved")
    return path


# ════════════════════════════════════════════════════════════
# SECTION 6 — INTEGRATED CORRELATIONS & INSIGHTS
# ════════════════════════════════════════════════════════════


def plot_correlations(D, workout_df, fitbod_df, out):
    S()
    fig = plt.figure(figsize=(20, 13), facecolor=C["bg"])
    section_header(
        fig,
        "INTEGRATED CORRELATIONS & CROSS-DOMAIN INSIGHTS",
        "All metrics · Sleep→Recovery · Load→Body Comp · Strength→VO2Max",
    )
    gs = mgridspec.GridSpec(
        2, 3, figure=fig, hspace=0.5, wspace=0.38, top=0.93, bottom=0.05
    )

    # ─ 6a: Correlation matrix ─
    ax1 = fig.add_subplot(gs[:, :2])
    key_cols = [
        c
        for c in [
            "weight_kg",
            "lean_mass_kg",
            "body_fat_pct",
            "muscle_mass_kg",
            "visceral_fat",
            "rhr",
            "hrv",
            "vo2max",
            "hr_recovery",
            "wrist_temp_delta",
            "sleep_total_min",
            "sleep_rem_min",
            "sleep_deep_min",
            "sleep_efficiency",
            "active_cal",
            "steps",
            "exercise_min",
            "recovery_score",
            "acwr",
        ]
        if c in D.columns and D[c].notna().sum() > 7
    ]

    nice = {
        "weight_kg": "Weight",
        "lean_mass_kg": "Lean Mass",
        "body_fat_pct": "Body Fat%",
        "muscle_mass_kg": "Muscle",
        "visceral_fat": "Visceral Fat",
        "rhr": "Resting HR",
        "hrv": "HRV",
        "vo2max": "VO2 Max",
        "hr_recovery": "HR Recovery",
        "wrist_temp_delta": "Wrist Temp",
        "sleep_total_min": "Sleep Total",
        "sleep_rem_min": "Sleep REM",
        "sleep_deep_min": "Sleep Deep",
        "sleep_efficiency": "Sleep Eff%",
        "active_cal": "Active Cal",
        "steps": "Steps",
        "exercise_min": "Exercise Min",
        "recovery_score": "Recovery Score",
        "acwr": "ACWR",
    }
    if len(key_cols) >= 4:
        corr = D[key_cols].resample("W-MON").mean(numeric_only=True).dropna(how="all").corr()
        corr.index = [nice.get(c, c) for c in corr.index]
        corr.columns = [nice.get(c, c) for c in corr.columns]
        mask = np.triu(np.ones_like(corr, dtype=bool))
        cmap = LinearSegmentedColormap.from_list(
            "div", [C["red"], C["panel"], C["green"]]
        )
        sns.heatmap(
            corr,
            ax=ax1,
            mask=mask,
            cmap=cmap,
            center=0,
            annot=True,
            fmt=".2f",
            annot_kws={"size": 6.5},
            linewidths=0.3,
            linecolor=C["bg"],
            vmin=-1,
            vmax=1,
            cbar_kws={"label": "Pearson r"},
        )
        ax1.tick_params(colors=C["sub"], labelsize=7)
    ax1.set_title("Weekly Metric Correlation Matrix")

    # ─ 6b: Sleep → Next-day HRV ─
    ax2 = fig.add_subplot(gs[0, 2])
    if "sleep_total_min" in D.columns and "hrv" in D.columns:
        sleep_h = D["sleep_total_min"].shift(1)  # previous night's sleep
        mg = pd.concat(
            [sleep_h.rename("sleep"), D["hrv"].rename("hrv")], axis=1
        ).dropna()
        if len(mg) >= 5:
            ax2.scatter(mg["sleep"] / 60, mg["hrv"], color=C["purple"], alpha=0.5, s=18)
            m, b, r, p, _ = stats.linregress(mg["sleep"], mg["hrv"])
            xl = np.linspace(mg["sleep"].min(), mg["sleep"].max(), 100)
            ax2.plot(xl / 60, m * xl + b, "--", color=C["green"], lw=1.5)
            ax2.set_xlabel("Sleep Previous Night (h)")
            ax2.set_ylabel("Next-day HRV (ms)")
            ax2.text(
                0.05,
                0.95,
                f"r={r:.2f}",
                transform=ax2.transAxes,
                color=C["green"],
                fontsize=8,
            )
    ax2.set_title("Sleep → Next-day HRV")
    ax2.grid(True, alpha=0.2)

    # ─ 6c: Strength volume vs lean mass ─
    ax3 = fig.add_subplot(gs[1, 2])
    if fitbod_df is not None and not fitbod_df.empty and "lean_mass_kg" in D.columns:
        fdf = fitbod_df.copy()
        fdf["week"] = fdf["date"].dt.to_period("W").apply(lambda r: r.start_time)
        wvol = fdf.groupby("week")["volume_kg"].sum() / 1000
        wlean = D["lean_mass_kg"].resample("W-MON").mean()
        mg = pd.concat([wvol.rename("vol"), wlean.rename("lean")], axis=1).dropna()
        if len(mg) >= 4:
            ax3.scatter(mg["vol"], mg["lean"], color=C["green"], alpha=0.65, s=25)
            m, b, r, p, _ = stats.linregress(mg["vol"], mg["lean"])
            xl = np.linspace(mg["vol"].min(), mg["vol"].max(), 100)
            ax3.plot(xl, m * xl + b, "--", color=C["accent"], lw=1.5)
            ax3.set_xlabel("Weekly Volume (tonnes)")
            ax3.set_ylabel("Lean Mass (kg)")
            ax3.text(
                0.05,
                0.95,
                f"r={r:.2f}",
                transform=ax3.transAxes,
                color=C["accent"],
                fontsize=8,
            )
    else:
        ax3.text(
            0.5,
            0.5,
            "Need Fitbod + lean mass data",
            transform=ax3.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax3.set_title("Training Volume → Lean Mass")
    ax3.grid(True, alpha=0.2)

    path = os.path.join(out, "s06_correlations.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=C["bg"])
    plt.close()
    print("   ✅ Section 6 saved")
    return path


# ════════════════════════════════════════════════════════════
# INSIGHTS TEXT
# ════════════════════════════════════════════════════════════


# ════════════════════════════════════════════════════════════
# SECTION 7 — RUNNING FORM ANALYTICS (Watch Ultra 2)
# ════════════════════════════════════════════════════════════


def plot_running_form(D, workout_df, out):
    S()
    fig = plt.figure(figsize=(20, 15), facecolor=C["bg"])
    section_header(
        fig,
        "RUNNING FORM ANALYTICS  (Apple Watch Ultra 2 Biomechanics)",
        "Running Power · Cadence · Stride Length · Vertical Oscillation · Ground Contact Time · Form Score",
    )
    gs = mgridspec.GridSpec(
        3, 3, figure=fig, hspace=0.54, wspace=0.35, top=0.93, bottom=0.05
    )

    running_metrics = {
        "run_power_w": ("Running Power", "W", C["accent"], None, None),
        "run_cadence_spm": ("Cadence", "spm", C["green"], 170, 180),
        "run_stride_m": ("Stride Length", "m", C["teal"], None, None),
        "run_vert_osc_cm": ("Vert Oscillation", "cm", C["orange"], None, None),
        "run_gct_ms": ("Ground Contact", "ms", C["purple"], None, None),
        "run_form_score": ("Form Score", "", C["yellow"], None, None),
    }

    positions = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2)]
    has_any = False

    for (row, col_idx), (metric, (label, unit, color, opt_lo, opt_hi)) in zip(
        positions, running_metrics.items()
    ):
        ax = fig.add_subplot(gs[row, col_idx])
        s = D.get(metric, pd.Series()).dropna()
        s7_key = f"{metric}_7d"
        s7 = D.get(s7_key, pd.Series()).dropna()

        if len(s) >= 3:
            has_any = True
            ax.plot(s.index, s.values, ".", color=color, alpha=0.2, ms=2.5)
            if len(s7) >= 2:
                ax.plot(s7.index, s7.values, color=color, lw=2.2)
                ax.fill_between(s7.index, s7.values, alpha=0.12, color=color)
                annotate(ax, s7, color, unit)
            # Optimal zone shading
            if opt_lo and opt_hi:
                ax.axhspan(
                    opt_lo,
                    opt_hi,
                    alpha=0.08,
                    color=C["green"],
                    label=f"Optimal {opt_lo}–{opt_hi}",
                )
                ax.legend(fontsize=7, loc="lower right")
            # Special reference lines
            if metric == "run_form_score":
                ax.set_ylim(0, 100)
                ax.axhline(75, color=C["green"], lw=0.8, ls="--", alpha=0.6)
                ax.axhline(50, color=C["orange"], lw=0.8, ls="--", alpha=0.6)
            if metric == "run_gct_ms":
                ax.axhline(
                    240,
                    color=C["green"],
                    lw=0.8,
                    ls="--",
                    alpha=0.6,
                    label="Elite <240ms",
                )
                ax.axhline(
                    300,
                    color=C["red"],
                    lw=0.8,
                    ls="--",
                    alpha=0.6,
                    label="Novice >300ms",
                )
                ax.legend(fontsize=6)
            if metric == "run_vert_osc_cm":
                ax.axhline(
                    6,
                    color=C["green"],
                    lw=0.8,
                    ls="--",
                    alpha=0.6,
                    label="Efficient <6cm",
                )
                ax.axhline(
                    10,
                    color=C["orange"],
                    lw=0.8,
                    ls="--",
                    alpha=0.6,
                    label="Wasteful >10cm",
                )
                ax.legend(fontsize=6)
            # Stats annotation
            cur = s.iloc[-1]
            ax.text(
                0.99,
                0.03,
                f"Latest: {cur:.1f}{unit}",
                transform=ax.transAxes,
                ha="right",
                va="bottom",
                fontsize=9,
                color=color,
                fontweight="bold",
            )
        else:
            ax.text(
                0.5,
                0.5,
                f"No {label} data\n(Record outdoor runs with Workout app)",
                transform=ax.transAxes,
                ha="center",
                va="center",
                color=C["sub"],
                fontsize=9,
            )
            ax.axis("off")

        ax.set_title(label)
        ax.set_ylabel(unit if unit else "Score")
        ax.grid(True, alpha=0.2)
        fmt_x(ax, "week")

    if not has_any:
        # Full-panel message
        for ax in fig.get_axes():
            ax.axis("off")
        fig.text(
            0.5,
            0.5,
            (
                "No running form data found.\n\n"
                "To capture these metrics:\n"
                "\u2022 Record runs with Apple Watch Workout app\n"
                "\u2022 Run outdoors with GPS active\n"
                "\u2022 Requires watchOS 9+ on Series 8 / Ultra"
            ),
            ha="center",
            va="center",
            fontsize=13,
            color=C["sub"],
            transform=fig.transFigure,
        )

    # Row 3: Running Performance Summary
    ax_perf = fig.add_subplot(gs[2, :])
    if not workout_df.empty:
        runs = workout_df[workout_df["type"] == "Running"].copy()
        if len(runs) >= 3:
            runs = runs.sort_values("date")
            runs["pace_min_km"] = np.where(
                (runs["distance_km"] > 0.1) & (runs["duration_min"] > 0),
                runs["duration_min"] / runs["distance_km"],
                np.nan,
            )
            runs["efficiency"] = np.where(
                runs["duration_min"] > 0,
                runs["calories"] / runs["duration_min"],
                np.nan,
            )
            ax_twin = ax_perf.twinx()
            ax_perf.bar(
                runs["date"],
                runs["distance_km"],
                width=1.5,
                color=C["accent"],
                alpha=0.6,
                label="Distance (km)",
            )
            valid_pace = runs.dropna(subset=["pace_min_km"])
            if len(valid_pace) >= 2:
                ax_twin.plot(
                    valid_pace["date"],
                    valid_pace["pace_min_km"],
                    "o-",
                    color=C["yellow"],
                    lw=2,
                    ms=4,
                    label="Pace (min/km)",
                )
                ax_twin.set_ylabel("Pace (min/km)", color=C["yellow"])
                ax_twin.tick_params(colors=C["yellow"])
                ax_twin.invert_yaxis()  # lower pace = faster
            ax_perf.set_ylabel("Distance (km)")
            h1, l1 = ax_perf.get_legend_handles_labels()
            h2, l2 = ax_twin.get_legend_handles_labels()
            ax_perf.legend(h1 + h2, l1 + l2, ncol=2, fontsize=7, loc="upper left")
        else:
            ax_perf.text(
                0.5,
                0.5,
                "Need 3+ running sessions for performance chart",
                transform=ax_perf.transAxes,
                ha="center",
                va="center",
                color=C["sub"],
            )
    ax_perf.set_title("Running Session Distance & Pace History")
    ax_perf.grid(True, alpha=0.2)
    fmt_x(ax_perf)

    path = os.path.join(out, "s07_running_form.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=C["bg"])
    plt.close()
    print("   ✅ Section 7 saved")
    return path


# ════════════════════════════════════════════════════════════
# SECTION 8 — WALKING QUALITY & WELLNESS HABITS
# ════════════════════════════════════════════════════════════


def plot_wellness(D, out):
    S()
    fig = plt.figure(figsize=(20, 14), facecolor=C["bg"])
    section_header(
        fig,
        "WALKING QUALITY & WELLNESS HABITS  (Apple Watch Ultra 2)",
        "Walking Steadiness · Asymmetry · Daylight · Mindfulness · Stand Hours · Flights",
    )
    gs = mgridspec.GridSpec(
        3, 3, figure=fig, hspace=0.54, wspace=0.35, top=0.93, bottom=0.05
    )

    # ─ 8a: Walking Steadiness ─
    ax1 = fig.add_subplot(gs[0, 0])
    if "walk_steadiness" in D.columns and D["walk_steadiness"].notna().any():
        ws = D["walk_steadiness"].dropna() * 100  # to %
        ws7 = D.get("walk_steadiness_7d", D["walk_steadiness"]).dropna() * 100
        ok_days = (ws >= 93).sum()
        low_days = ((ws >= 80) & (ws < 93)).sum()
        vlow_days = (ws < 80).sum()
        ax1.fill_between(ws.index, ws.values, alpha=0.15, color=C["green"])
        ax1.plot(ws.index, ws.values, ".", color=C["green"], alpha=0.3, ms=2)
        ax1.plot(ws7.index, ws7.values, color=C["green"], lw=2)
        ax1.axhspan(93, 100, alpha=0.06, color=C["green"])
        ax1.axhspan(80, 93, alpha=0.06, color=C["yellow"])
        ax1.axhspan(0, 80, alpha=0.06, color=C["red"])
        ax1.axhline(93, color=C["green"], lw=0.8, ls="--", label="OK ≥93%")
        ax1.axhline(80, color=C["orange"], lw=0.8, ls="--", label="Low <93%")
        ax1.set_ylabel("%")
        ax1.text(
            0.98,
            0.97,
            f"OK: {ok_days}d | Low: {low_days}d | VLow: {vlow_days}d",
            transform=ax1.transAxes,
            ha="right",
            va="top",
            fontsize=7,
            color=C["sub"],
        )
        ax1.legend(fontsize=7)
    else:
        ax1.text(
            0.5,
            0.5,
            "No Walking Steadiness data",
            transform=ax1.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax1.set_title("Walking Steadiness")
    ax1.grid(True, alpha=0.2)
    fmt_x(ax1, "week")

    # ─ 8b: Walking Asymmetry ─
    ax2 = fig.add_subplot(gs[0, 1])
    if "walk_asymmetry" in D.columns and D["walk_asymmetry"].notna().any():
        wa = D["walk_asymmetry"].dropna() * 100
        wa7 = D.get("walk_asymmetry_7d", D["walk_asymmetry"]).dropna() * 100
        ax2.plot(wa.index, wa.values, ".", color=C["pink"], alpha=0.3, ms=2)
        ax2.plot(wa7.index, wa7.values, color=C["pink"], lw=2)
        ax2.axhline(5, color=C["green"], lw=0.8, ls="--", label="Normal <5%")
        ax2.axhline(10, color=C["orange"], lw=0.8, ls="--", label="Concern >10%")
        ax2.set_ylabel("% asymmetry")
        ax2.legend(fontsize=7)
        annotate(ax2, wa7, C["pink"], "%")
    else:
        ax2.text(
            0.5,
            0.5,
            "No asymmetry data",
            transform=ax2.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax2.set_title("Walking Asymmetry")
    ax2.grid(True, alpha=0.2)
    fmt_x(ax2, "week")

    # ─ 8c: Walking Speed ─
    ax3 = fig.add_subplot(gs[0, 2])
    if "walk_speed_mps" in D.columns and D["walk_speed_mps"].notna().any():
        ws_spd = D["walk_speed_mps"].dropna()
        ws7_spd = D.get("walk_speed_mps_7d", D["walk_speed_mps"]).dropna()
        ax3.plot(ws_spd.index, ws_spd.values, ".", color=C["teal"], alpha=0.3, ms=2)
        ax3.plot(ws7_spd.index, ws7_spd.values, color=C["teal"], lw=2)
        ax3.fill_between(ws7_spd.index, ws7_spd.values, alpha=0.12, color=C["teal"])
        ax3.axhline(1.4, color=C["yellow"], lw=0.8, ls="--", label="Avg adult 1.4m/s")
        ax3.set_ylabel("m/s")
        ax3.legend(fontsize=7)
        annotate(ax3, ws7_spd, C["teal"], "m/s")
    else:
        ax3.text(
            0.5,
            0.5,
            "No walking speed data",
            transform=ax3.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax3.set_title("Walking Speed")
    ax3.grid(True, alpha=0.2)
    fmt_x(ax3, "week")

    # ─ 8d: Daylight Exposure ─
    ax4 = fig.add_subplot(gs[1, 0])
    if "daylight_min" in D.columns and D["daylight_min"].notna().any():
        dl = D["daylight_min"].resample("W-MON").sum().dropna() / 7  # avg per day
        colors_dl = [
            C["yellow"] if v >= 20 else C["orange"] if v >= 10 else C["red"]
            for v in dl.values
        ]
        ax4.bar(
            dl.index, dl.values, width=5, color=colors_dl, alpha=0.85, edgecolor=C["bg"]
        )
        ax4.axhline(20, color=C["yellow"], lw=1.5, ls="--", label="Target ≥20min/day")
        ax4.set_ylabel("Min/day (weekly avg)")
        ax4.legend(fontsize=7)
    else:
        ax4.text(
            0.5,
            0.5,
            "No daylight data (requires iPhone 15+ / Watch Ultra)",
            transform=ax4.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax4.set_title("Daily Daylight Exposure")
    ax4.grid(True, alpha=0.2, axis="y")
    fmt_x(ax4)

    # ─ 8e: Mindfulness ─
    ax5 = fig.add_subplot(gs[1, 1])
    if "mindful_min" in D.columns and D["mindful_min"].notna().any():
        md_w = D["mindful_min"].resample("W-MON").sum().dropna()
        ax5.bar(
            md_w.index,
            md_w.values,
            width=5,
            color=C["purple"],
            alpha=0.85,
            edgecolor=C["bg"],
        )
        ax5.axhline(
            md_w.mean(),
            color=C["yellow"],
            lw=1.5,
            ls="--",
            label=f"Avg {md_w.mean():.0f} min/wk",
        )
        ax5.set_ylabel("Min/week")
        ax5.legend(fontsize=7)
        # Cumulative
        ax5_t = ax5.twinx()
        ax5_t.plot(
            md_w.index, md_w.cumsum(), color=C["teal"], lw=1.5, label="Cumulative"
        )
        ax5_t.set_ylabel("Cumulative min", color=C["teal"])
        ax5_t.tick_params(colors=C["teal"])
    else:
        ax5.text(
            0.5,
            0.5,
            "No mindfulness data (Use Mindfulness app or Breathe)",
            transform=ax5.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax5.set_title("Mindful Minutes")
    ax5.grid(True, alpha=0.2, axis="y")
    fmt_x(ax5)

    # ─ 8f: Stand Hours ─
    ax6 = fig.add_subplot(gs[1, 2])
    if "stand_min" in D.columns and D["stand_min"].notna().any():
        stand_h = D["stand_min"] / 60
        stand_h7 = D.get("stand_min_7d", D["stand_min"]) / 60
        ax6.plot(D.index, stand_h, ".", color=C["lime"], alpha=0.2, ms=2)
        ax6.plot(D.index, stand_h7, color=C["lime"], lw=2)
        ax6.fill_between(D.index, stand_h7, alpha=0.12, color=C["lime"])
        ax6.axhline(12, color=C["green"], lw=0.8, ls="--", label="Apple 12h goal")
        ax6.set_ylabel("Hours stood")
        ax6.legend(fontsize=7)
        annotate(ax6, stand_h7.dropna(), C["lime"], "h")
    ax6.set_title("Daily Stand Hours")
    ax6.grid(True, alpha=0.2)
    fmt_x(ax6, "week")

    # ─ 8g: Flights climbed ─
    ax7 = fig.add_subplot(gs[2, 0])
    if "flights" in D.columns and D["flights"].notna().any():
        fl_w = D["flights"].resample("W-MON").sum().dropna() / 7
        ax7.fill_between(fl_w.index, fl_w.values, alpha=0.15, color=C["cyan"])
        ax7.plot(fl_w.index, fl_w.values, color=C["cyan"], lw=2)
        ax7.axhline(10, color=C["yellow"], lw=0.8, ls="--", label="10 flights/day")
        ax7.set_ylabel("Flights/day (weekly avg)")
        ax7.legend(fontsize=7)
        annotate(ax7, fl_w, C["cyan"], "")
    ax7.set_title("Flights Climbed")
    ax7.grid(True, alpha=0.2)
    fmt_x(ax7)

    # ─ 8h: Monthly KPI delta table ─
    ax8 = fig.add_subplot(gs[2, 1:])
    ax8.axis("off")
    ax8.text(
        0.5,
        0.99,
        "MONTH-OVER-MONTH PROGRESS SUMMARY",
        transform=ax8.transAxes,
        ha="center",
        fontsize=10,
        fontweight="bold",
        color=C["accent"],
        va="top",
    )

    kpi_map = [
        ("weight_kg", "Weight", "kg", False),
        ("lean_mass_kg", "Lean Mass", "kg", True),
        ("body_fat_pct", "Body Fat", "%", False, 100),
        ("rhr", "Resting HR", "bpm", False),
        ("hrv", "HRV", "ms", True),
        ("vo2max", "VO2 Max", "", True),
        ("sleep_total_min", "Sleep", "h", True, 1 / 60),
        ("sleep_deep_min", "Deep Sleep", "min", True),
        ("recovery_score", "Recovery Score", "", True),
        ("run_cadence_spm", "Run Cadence", "spm", True),
        ("walk_steadiness", "Walk Steadiness", "%", True, 100),
    ]

    months = D.resample("ME").mean(numeric_only=True)
    if len(months) >= 2:
        col_headers = [m.strftime("%b") for m in months.index[-6:]]
        header_row = ["Metric"] + col_headers + ["Trend"]
        col_w = [0.22] + [0.1] * len(col_headers) + [0.08]
        x_positions = [sum(col_w[:i]) for i in range(len(col_w))]

        # Header
        y = 0.88
        for xi, hdr, cw in zip(x_positions, header_row, col_w):
            ax8.text(
                xi,
                y,
                hdr,
                transform=ax8.transAxes,
                fontsize=7,
                color=C["accent"],
                fontweight="bold",
                va="top",
            )
        y -= 0.08
        ax8.plot(
            [0, 1], [y + 0.05, y + 0.05],
            transform=ax8.transAxes, color=C["border"], lw=0.5,
        )

        for kpi_info in kpi_map:
            metric = kpi_info[0]
            label = kpi_info[1]
            unit = kpi_info[2]
            higher_better = kpi_info[3]
            scale = kpi_info[4] if len(kpi_info) > 4 else 1

            if metric not in months.columns:
                continue

            row_vals = months[metric].iloc[-6:] * scale
            if row_vals.isna().all():
                continue

            ax8.text(
                x_positions[0],
                y,
                label,
                transform=ax8.transAxes,
                fontsize=7,
                color=C["text"],
                va="top",
            )

            for i, (mi, v) in enumerate(zip(months.index[-6:], row_vals)):
                if i + 1 >= len(x_positions):
                    break
                if pd.isna(v):
                    txt, col = "—", C["sub"]
                else:
                    fmt = f"{v:.0f}" if abs(v) >= 10 else f"{v:.1f}"
                    prev = row_vals.iloc[i - 1] if i > 0 else v
                    delta = v - prev
                    if abs(delta) < 0.01 or i == 0:
                        col = C["sub"]
                    else:
                        improved = (delta > 0) == higher_better
                        col = C["green"] if improved else C["red"]
                    txt = f"{fmt}{unit}"
                ax8.text(
                    x_positions[i + 1],
                    y,
                    txt,
                    transform=ax8.transAxes,
                    fontsize=7,
                    color=col,
                    va="top",
                )

            # Overall trend arrow
            sl, _, _, p = trend(row_vals.dropna())
            if sl is not None:
                improving = (sl > 0) == higher_better
                arrow = "▲" if sl > 0 else "▼"
                t_col = C["green"] if improving else C["red"]
                sig = "•" if p and p < 0.05 else ""
                ax8.text(
                    x_positions[-1],
                    y,
                    f"{arrow}{sig}",
                    transform=ax8.transAxes,
                    fontsize=9,
                    color=t_col,
                    va="top",
                    fontweight="bold",
                )

            y -= 0.085
            if y < 0:
                break

    path = os.path.join(out, "s08_wellness.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=C["bg"])
    plt.close()
    print("   ✅ Section 8 saved")
    return path


# ════════════════════════════════════════════════════════════
# SECTION 9 — WORKOUT DEEP DIVE (per-session stats)
# ════════════════════════════════════════════════════════════


def plot_workout_deepdive(D, workout_df, out):
    S()
    fig = plt.figure(figsize=(20, 14), facecolor=C["bg"])
    section_header(
        fig,
        "WORKOUT PERFORMANCE DEEP DIVE",
        "Per-session HR · Calories Efficiency · VO2Max vs Training · AFib · Dive Data",
    )
    gs = mgridspec.GridSpec(
        3, 3, figure=fig, hspace=0.54, wspace=0.35, top=0.93, bottom=0.05
    )

    # ─ 9a: Avg HR per workout session ─
    ax1 = fig.add_subplot(gs[0, :2])
    if not workout_df.empty and "hr_avg" in workout_df.columns:
        wdf = workout_df.dropna(subset=["hr_avg"]).copy()
        if len(wdf) >= 3:
            type_colors = {
                t: c
                for t, c in zip(
                    wdf["type"].unique(),
                    [
                        C["accent"],
                        C["green"],
                        C["orange"],
                        C["purple"],
                        C["teal"],
                        C["pink"],
                        C["yellow"],
                        C["red"],
                    ],
                )
            }
            for wtype, group in wdf.groupby("type"):
                col = type_colors.get(wtype, C["sub"])
                ax1.scatter(
                    group["date"],
                    group["hr_avg"],
                    color=col,
                    s=25,
                    alpha=0.7,
                    label=wtype,
                    zorder=5,
                )
            # Max HR overlay
            wdf_max = wdf.dropna(subset=["hr_max"])
            if not wdf_max.empty:
                ax1.scatter(
                    wdf_max["date"],
                    wdf_max["hr_max"],
                    color=C["red"],
                    s=12,
                    alpha=0.4,
                    marker="^",
                    label="Max HR",
                )
            ax1.set_ylabel("Heart Rate (bpm)")
            ax1.legend(ncol=4, fontsize=6.5, loc="upper left")
        else:
            ax1.text(
                0.5,
                0.5,
                "Need 3+ workouts with HR data",
                transform=ax1.transAxes,
                ha="center",
                va="center",
                color=C["sub"],
            )
    else:
        ax1.text(
            0.5,
            0.5,
            "No per-session HR data. Record workouts with Apple Watch.",
            transform=ax1.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax1.set_title("Avg & Max Heart Rate per Workout Session")
    ax1.grid(True, alpha=0.2)
    fmt_x(ax1)

    # ─ 9b: Workout type distribution (pie) ─
    ax2 = fig.add_subplot(gs[0, 2])
    if not workout_df.empty:
        type_counts = workout_df["type"].value_counts().head(7)
        palette = [
            C["accent"],
            C["green"],
            C["orange"],
            C["purple"],
            C["teal"],
            C["pink"],
            C["yellow"],
        ][: len(type_counts)]
        ax2.pie(
            type_counts.values,
            labels=type_counts.index,
            autopct=lambda p: f"{p:.0f}%",
            colors=palette,
            startangle=90,
            textprops={"color": C["text"], "fontsize": 8},
            wedgeprops={"edgecolor": C["bg"], "linewidth": 1.5},
        )
    ax2.set_title("Workout Types")

    # ─ 9c: Calorie efficiency (cal/min) by type ─
    ax3 = fig.add_subplot(gs[1, 0])
    if not workout_df.empty:
        wdf = workout_df.copy()
        wdf["cal_per_min"] = np.where(
            wdf["duration_min"] > 0, wdf["calories"] / wdf["duration_min"], np.nan
        )
        eff = (
            wdf.dropna(subset=["cal_per_min"])
            .groupby("type")["cal_per_min"]
            .median()
            .sort_values(ascending=False)
            .head(8)
        )
        if len(eff) >= 2:
            colors_e = [
                C["accent"],
                C["green"],
                C["orange"],
                C["purple"],
                C["teal"],
                C["pink"],
                C["yellow"],
                C["red"],
            ][: len(eff)]
            bars = ax3.barh(
                eff.index, eff.values, color=colors_e, alpha=0.85, edgecolor=C["bg"]
            )
            for bar, v in zip(bars, eff.values):
                ax3.text(
                    v + 0.1,
                    bar.get_y() + bar.get_height() / 2,
                    f"{v:.1f}",
                    va="center",
                    fontsize=7.5,
                    color=C["text"],
                )
            ax3.set_xlabel("Cal/min (median)")
    ax3.set_title("Calorie Efficiency by Type")
    ax3.grid(True, alpha=0.2, axis="x")

    # ─ 9d: VO2Max classification over time ─
    ax4 = fig.add_subplot(gs[1, 1])
    if "vo2max" in D.columns and D["vo2max"].notna().any():
        vo2 = D["vo2max"].dropna()
        vo2_7 = D.get("vo2max_7d", D["vo2max"]).dropna()
        # Color by zone
        zone_bounds = [0, 38, 43.9, 51, 56, 200]
        zone_colors = [C["red"], C["orange"], C["yellow"], C["green"], C["cyan"]]
        zone_labels = ["Poor", "Fair", "Good", "Excellent", "Superior"]
        for i, (lo, hi, zc, zl) in enumerate(
            zip(zone_bounds, zone_bounds[1:], zone_colors, zone_labels)
        ):
            ax4.axhspan(lo, hi, alpha=0.08, color=zc, label=f"{zl} {lo:.0f}–{hi:.0f}")
        ax4.plot(vo2.index, vo2.values, ".", color=C["green"], alpha=0.3, ms=3)
        ax4.plot(vo2_7.index, vo2_7.values, color=C["green"], lw=2.2)
        ax4.legend(fontsize=6, loc="upper left")
        ax4.set_ylabel("mL/kg/min")
        annotate(ax4, vo2_7, C["green"], "")
        cur_zone = "—"
        if len(vo2) > 0:
            cv = vo2.iloc[-1]
            for lo, hi, zl in zip(zone_bounds, zone_bounds[1:], zone_labels):
                if lo <= cv < hi:
                    cur_zone = zl
                    break
        ax4.text(
            0.99,
            0.03,
            f"Zone: {cur_zone}",
            transform=ax4.transAxes,
            ha="right",
            va="bottom",
            fontsize=9,
            color=C["green"],
            fontweight="bold",
        )
    else:
        ax4.text(
            0.5,
            0.5,
            "No VO2 Max data",
            transform=ax4.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax4.set_title("VO2 Max & Cardio Fitness Zone")
    ax4.grid(True, alpha=0.2)
    fmt_x(ax4, "week")

    # ─ 9e: METs distribution ─
    ax5 = fig.add_subplot(gs[1, 2])
    if not workout_df.empty and "avg_mets" in workout_df.columns:
        mets = workout_df.dropna(subset=["avg_mets"])
        if len(mets) >= 3:
            ax5.hist(
                mets["avg_mets"],
                bins=20,
                color=C["orange"],
                alpha=0.8,
                edgecolor=C["bg"],
            )
            ax5.axvline(
                mets["avg_mets"].median(),
                color=C["yellow"],
                lw=2,
                ls="--",
                label=f"Median {mets['avg_mets'].median():.1f}",
            )
            ax5.axvspan(6, 8.9, alpha=0.06, color=C["yellow"], label="Moderate 6-8.9")
            ax5.axvspan(9, 50, alpha=0.06, color=C["red"], label="Vigorous ≥9")
            ax5.set_xlabel("MET value")
            ax5.set_ylabel("Sessions")
            ax5.legend(fontsize=7)
    else:
        ax5.text(
            0.5,
            0.5,
            "No METs data",
            transform=ax5.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax5.set_title("Workout Intensity (METs Dist.)")
    ax5.grid(True, alpha=0.2, axis="y")

    # ─ 9f: AFib events (if any) ─
    ax6 = fig.add_subplot(gs[2, 0])
    if "afib_burden" in D.columns and D["afib_burden"].notna().any():
        afib = D["afib_burden"].dropna()
        has_events = (afib > 0).any()
        if has_events:
            ax6.bar(afib.index, afib.values * 100, width=1, color=C["red"], alpha=0.8)
            ax6.set_ylabel("AFib burden %")
            ax6.text(
                0.5,
                0.97,
                "⚠ AFib episodes detected — consult your physician",
                transform=ax6.transAxes,
                ha="center",
                va="top",
                fontsize=8,
                color=C["red"],
                bbox=dict(boxstyle="round", fc=C["card"], ec=C["red"]),
            )
        else:
            ax6.text(
                0.5,
                0.5,
                "✓ No AFib events detected",
                transform=ax6.transAxes,
                ha="center",
                va="center",
                fontsize=11,
                color=C["green"],
                fontweight="bold",
            )
    else:
        ax6.text(
            0.5,
            0.5,
            "No AFib monitoring data (Requires ECG + irregular rhythm notifications on)",
            transform=ax6.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax6.set_title("AFib Burden")
    ax6.grid(True, alpha=0.2)
    fmt_x(ax6, "week")

    # ─ 9g: Elevation gained per run ─
    ax7 = fig.add_subplot(gs[2, 1])
    if not workout_df.empty and "elev_asc_m" in workout_df.columns:
        elev = workout_df[workout_df["type"] == "Running"].dropna(subset=["elev_asc_m"])
        if len(elev) >= 3:
            ax7.bar(
                elev["date"],
                elev["elev_asc_m"],
                width=1.5,
                color=C["lime"],
                alpha=0.8,
                edgecolor=C["bg"],
            )
            ax7.set_ylabel("Elevation gained (m)")
        else:
            ax7.text(
                0.5,
                0.5,
                "Need 3+ runs with elevation",
                transform=ax7.transAxes,
                ha="center",
                va="center",
                color=C["sub"],
            )
    else:
        ax7.text(
            0.5,
            0.5,
            "No elevation data",
            transform=ax7.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax7.set_title("Running Elevation Gain")
    ax7.grid(True, alpha=0.2)
    fmt_x(ax7)

    # ─ 9h: Dive data (Ultra exclusive) ─
    ax8 = fig.add_subplot(gs[2, 2])
    if "dive_depth_m" in D.columns and D["dive_depth_m"].notna().any():
        dive = D["dive_depth_m"].dropna()
        ax8.bar(dive.index, dive.values, width=1, color=C["cyan"], alpha=0.8)
        ax8.invert_yaxis()
        ax8.set_ylabel("Max depth (m)")
        ax8.text(
            0.5,
            0.05,
            f"Deepest: {dive.max():.1f}m  |  Dives: {(dive > 0).sum()}",
            transform=ax8.transAxes,
            ha="center",
            fontsize=8.5,
            color=C["cyan"],
        )
    else:
        ax8.text(
            0.5,
            0.5,
            "No dive data (Ultra Dive feature)",
            transform=ax8.transAxes,
            ha="center",
            va="center",
            color=C["sub"],
        )
    ax8.set_title("Dive Depth (Ultra)")
    ax8.grid(True, alpha=0.2)
    fmt_x(ax8, "week")

    path = os.path.join(out, "s09_workout_deepdive.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=C["bg"])
    plt.close()
    print("   ✅ Section 9 saved")
    return path


def generate_insights(D, sleep_df, workout_df, fitbod_df, t0, t1):
    days = (t1 - t0).days + 1
    lines = [
        "═" * 68,
        "  APPLE HEALTH + WATCH ULTRA 2 + FITBOD — INSIGHTS REPORT v3",
        "═" * 68,
        f"\nPeriod: {t0.date()} → {t1.date()}  ({days} days)\n",
    ]

    def first_last(col, scale=1):
        s = D.get(col, pd.Series()).dropna() * scale
        return (float(s.iloc[0]), float(s.iloc[-1])) if len(s) >= 2 else (None, None)

    def avg(col, scale=1):
        s = D.get(col, pd.Series()).dropna() * scale
        return f"{s.mean():.1f}" if len(s) else "N/A"

    lines.append("📊  BODY COMPOSITION")
    for col, label, unit, piu, sc in [
        ("weight_kg", "Body Weight", "kg", False, 1),
        ("lean_mass_kg", "Lean Mass", "kg", True, 1),
        ("body_fat_pct", "Body Fat", "%", False, 100),
        ("muscle_mass_kg", "Muscle Mass", "kg", True, 1),
        ("bone_mass_kg", "Bone Mass", "kg", True, 1),
        ("water_pct", "Hydration", "%", True, 100),
        ("visceral_fat", "Visceral Fat", "", False, 1),
    ]:
        f, l = first_last(col, sc)
        if f is None:
            continue
        d = l - f
        p = (d / abs(f) * 100) if f else 0
        sl, _, r2, pv = trend(D.get(col, pd.Series()).dropna() * sc)
        pw = (sl or 0) * 7
        lines.append(
            f"  • {label:18s}  {f:.1f} → {l:.1f}{unit}  ({d:+.2f}, {p:+.1f}%)  "
            f"[{pw:+.2f}{unit}/wk, R²={(r2 if r2 else 0):.2f}]"
        )

    lines.append("\n🌙  SLEEP (Watch Ultra 2)")
    for col, label, unit in [
        ("sleep_total_min", "Total Sleep", "h"),
        ("sleep_rem_min", "REM", "min"),
        ("sleep_deep_min", "Deep", "min"),
        ("sleep_efficiency", "Efficiency", "%"),
    ]:
        s = D.get(col, pd.Series()).dropna()
        if len(s) < 2:
            continue
        divisor = 60 if unit == "h" else 1
        lines.append(
            f"  • {label:16s}  avg={s.mean() / divisor:.1f}{unit}  "
            f"min={s.min() / divisor:.1f}  max={s.max() / divisor:.1f}"
        )

    lines.append("\n💗  VITALS & RECOVERY")
    for col, label, unit, good_up in [
        ("hrv", "HRV SDNN", "ms", True),
        ("rhr", "Resting HR", "bpm", False),
        ("vo2max", "VO2 Max", "mL/kg/min", True),
        ("hr_recovery", "HR Recovery", "bpm", True),
        ("spo2", "SpO2", "%", True),
        ("wrist_temp_delta", "Wrist Temp Δ", "°C", True),
        ("recovery_score", "Recovery Score", "", True),
    ]:
        s = D.get(col, pd.Series()).dropna()
        if len(s) < 3:
            continue
        sl, _, r2, _ = trend(s)
        pw = (sl or 0) * 7
        dir_ = (
            "▲ improving"
            if (pw > 0) == good_up
            else "▼ declining" if abs(pw) > 0.01 else "→ stable"
        )
        lines.append(
            f"  • {label:20s}  avg={s.mean():.1f}{unit}  [{dir_}: {pw:+.2f}/wk]"
        )

    lines.append("\n💪  STRENGTH (Fitbod)")
    if fitbod_df is not None and not fitbod_df.empty:
        vol = fitbod_df["volume_kg"].sum() / 1000
        lines.append(f"  • Sets logged:      {len(fitbod_df):,}")
        lines.append(f"  • Unique exercises: {fitbod_df['exercise'].nunique()}")
        lines.append(f"  • Total volume:     {vol:.1f} tonnes")
        lines.append(
            f"  • Avg session vol:  {fitbod_df.groupby('day' if 'day' in fitbod_df else fitbod_df.index)['volume_kg'].sum().mean() / 1000:.2f}t"
        )
        for ex, rm in (
            fitbod_df.groupby("exercise")["e1rm"]
            .max()
            .sort_values(ascending=False)
            .head(5)
            .items()
        ):
            lines.append(f"      PR {ex}: {rm:.1f} kg e1RM")
    else:
        lines.append("  • No Fitbod data provided")

    lines.append("\n⚡  TRAINING LOAD")
    if "acwr" in D.columns:
        acwr = D["acwr"].dropna()
        overreach_days = (acwr > 1.3).sum()
        lines.append(f"  • Avg ACWR:        {acwr.mean():.2f}")
        lines.append(
            f"  • Days in optimal zone (0.8–1.3): {((acwr >= 0.8) & (acwr <= 1.3)).sum()}"
        )
        lines.append(f"  • Days overreaching (>1.3):       {overreach_days}")

    if not workout_df.empty:
        lines.append(f"  • Total sessions:  {len(workout_df)}")
        lines.append(
            f"  • Total time:      {workout_df['duration_min'].sum() / 60:.1f} h"
        )
        lines.append(
            f"  • Frequency:       {len(workout_df) / (days / 7):.1f} sessions/week"
        )

    lines.append("\n" + "═" * 68)
    return "\n".join(lines)


# ════════════════════════════════════════════════════════════
# PDF ASSEMBLY
# ════════════════════════════════════════════════════════════


def build_pdf(section_paths, insights, t0, t1, out):
    pdf_path = os.path.join(out, "apple_health_report_v4.pdf")

    with PdfPages(pdf_path) as pdf:
        # ── Cover ──
        fig, ax = plt.subplots(figsize=(11.69, 8.27), facecolor=C["bg"])
        ax.set_facecolor(C["bg"])
        ax.axis("off")
        ax.text(
            0.5,
            0.83,
            "APPLE HEALTH × WATCH ULTRA 2 × FITBOD",
            transform=ax.transAxes,
            ha="center",
            fontsize=24,
            fontweight="bold",
            color=C["text"],
        )
        ax.text(
            0.5,
            0.72,
            "Comprehensive Fitness & Health Report  v4",
            transform=ax.transAxes,
            ha="center",
            fontsize=16,
            color=C["accent"],
        )
        ax.text(
            0.5,
            0.61,
            f"{t0.strftime('%B %d, %Y')}  —  {t1.strftime('%B %d, %Y')}",
            transform=ax.transAxes,
            ha="center",
            fontsize=12,
            color=C["sub"],
        )
        ax.text(
            0.5,
            0.51,
            "Recovery · Sleep · Training Load · Body Composition · Strength · Running Form · Walking · Wellness",
            transform=ax.transAxes,
            ha="center",
            fontsize=9,
            color=C["green"],
            style="italic",
        )
        ax.plot(
            [0.15, 0.85], [0.47, 0.47],
            transform=ax.transAxes, color=C["border"], lw=1,
        )
        toc = [
            "1  Recovery & Vitals Dashboard (Watch Ultra 2)",
            "2  Sleep Architecture — REM · Core · Deep · Efficiency",
            "3  Training Load & ACWR — Periodization & Injury Risk",
            "4  Body Composition — Withings Segmental + Lean Mass",
            "5  Fitbod Strength Progression — 1RM · Volume · PRs",
            "6  Integrated Correlations — Sleep→HRV · Load→Body Comp",
            "7  Running Form Analytics — Power · Cadence · Stride · GCT",
            "8  Walking Quality & Wellness Habits — Daylight · Mindfulness",
            "9  Workout Deep Dive — HR zones · VO2 Class · AFib · Dive",
            "10 Key Findings Summary",
        ]
        for i, t in enumerate(toc):
            ax.text(
                0.28,
                0.40 - i * 0.048,
                t,
                transform=ax.transAxes,
                fontsize=9,
                color=C["sub"],
            )
        ax.text(
            0.5,
            0.03,
            f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            transform=ax.transAxes,
            ha="center",
            fontsize=7.5,
            color=C["border"],
        )
        pdf.savefig(fig, facecolor=C["bg"])
        plt.close()

        # ── Sections ──
        for p in section_paths:
            if not p or not os.path.exists(p):
                continue
            fig, ax = plt.subplots(figsize=(11.69, 8.27), facecolor=C["bg"])
            ax.set_facecolor(C["bg"])
            ax.axis("off")
            ax.imshow(
                plt.imread(p),
                aspect="auto",
                extent=[0, 1, 0, 1],
                transform=ax.transAxes,
            )
            pdf.savefig(fig, facecolor=C["bg"])
            plt.close()

        # ── Insights ──
        fig, ax = plt.subplots(figsize=(11.69, 8.27), facecolor=C["bg"])
        ax.set_facecolor(C["bg"])
        ax.axis("off")
        ax.text(
            0.05,
            0.97,
            "KEY FINDINGS SUMMARY",
            transform=ax.transAxes,
            fontsize=12,
            fontweight="bold",
            color=C["accent"],
            va="top",
        )
        wrapped = []
        for line in insights.split("\n"):
            wrapped.extend(wrap(line, 100) if len(line) > 100 else [line])
        ax.text(
            0.05,
            0.91,
            "\n".join(wrapped),
            transform=ax.transAxes,
            fontsize=7.5,
            color=C["text"],
            va="top",
            fontfamily="monospace",
            bbox=dict(
                boxstyle="round,pad=0.5", fc=C["card"], ec=C["border"], alpha=0.92
            ),
        )
        pdf.savefig(fig, facecolor=C["bg"])
        plt.close()

    print(f"   ✅ PDF: {pdf_path}")
    return pdf_path


# ════════════════════════════════════════════════════════════
# MAIN
# ════════════════════════════════════════════════════════════


def main():
    p = argparse.ArgumentParser(
        description="Apple Health + Watch Ultra 2 + Fitbod Report v4"
    )
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--zip", help="Apple Health export.zip")
    src.add_argument("--xml", help="Extracted export.xml")
    p.add_argument("--fitbod", help="Fitbod CSV export (optional but recommended)")
    p.add_argument("--start", required=True, help="Start date YYYY-MM-DD")
    p.add_argument("--end", required=True, help="End date YYYY-MM-DD")
    p.add_argument("--out", default=".", help="Output directory")
    args = p.parse_args()

    t0 = datetime.strptime(args.start, "%Y-%m-%d")
    t1 = datetime.strptime(args.end, "%Y-%m-%d").replace(hour=23, minute=59)
    os.makedirs(args.out, exist_ok=True)

    xml_path = unzip(args.zip) if args.zip else args.xml
    dfs, sleep_df, workout_df = parse_xml(xml_path, t0, t1)
    fitbod_df = parse_fitbod(args.fitbod, t0, t1) if args.fitbod else None

    print("\n📊 Building daily aggregates...")
    D = build_daily(dfs, sleep_df, workout_df, t0, t1)
    D.to_csv(os.path.join(args.out, "apple_health_daily.csv"))
    print(f"   ✅ {len(D.columns)} metrics, {len(D)} days")

    if fitbod_df is not None:
        fitbod_df.to_csv(os.path.join(args.out, "fitbod_processed.csv"), index=False)

    # Save detailed workout log
    if not workout_df.empty:
        workout_df.to_csv(os.path.join(args.out, "workouts_detailed.csv"), index=False)
        print(
            f"   ✅ Saved {len(workout_df)} workout sessions to workouts_detailed.csv"
        )

    print("\n🎨 Generating report sections...")
    paths = [
        plot_recovery_dashboard(D, args.out),
        plot_sleep(D, sleep_df, args.out),
        plot_training_load(D, workout_df, args.out),
        plot_body_composition(D, args.out),
        plot_strength(fitbod_df, args.out),
        plot_correlations(D, workout_df, fitbod_df, args.out),
        plot_running_form(D, workout_df, args.out),
        plot_wellness(D, args.out),
        plot_workout_deepdive(D, workout_df, args.out),
    ]

    insights = generate_insights(D, sleep_df, workout_df, fitbod_df, t0, t1)
    print("\n" + insights)
    with open(os.path.join(args.out, "insights_v4.txt"), "w") as f:
        f.write(insights)

    print("\n📄 Assembling PDF...")
    build_pdf(paths, insights, t0, t1, args.out)

    print(
        f"""
╔══════════════════════════════════════════════════════════╗
║           REPORT COMPLETE  ✅  v4  (9 sections)          ║
╠══════════════════════════════════════════════════════════╣
║  📄  apple_health_report_v4.pdf                          ║
║  📊  apple_health_daily.csv                              ║
║  💪  fitbod_processed.csv                                ║
║  💡  insights_v4.txt                                     ║
╠══════════════════════════════════════════════════════════╣
║  SECTIONS                                                ║
║  1  Recovery & Vitals Dashboard (Watch Ultra 2)          ║
║  2  Sleep Architecture (REM/Core/Deep)                   ║
║  3  Training Load & ACWR                                 ║
║  4  Body Composition (Withings Segmental)                ║
║  5  Fitbod Strength Progression                          ║
║  6  Integrated Correlations                              ║
║  7  Running Form Analytics (Ultra 2)                     ║
║  8  Walking Quality & Wellness Habits                    ║
║  9  Workout Deep Dive (HR · VO2 · AFib · Dive)          ║
║  10 Key Findings Summary                                 ║
╚══════════════════════════════════════════════════════════╝
"""
    )


if __name__ == "__main__":
    main()
