"""Apple Health XML parser.

This module implements parsing of Apple Health export data from XML files
or ZIP archives containing the export.
"""

import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from health_report.parsers.base import (
    DataParser,
    ParsedRecord,
    ParsedSleepRecord,
    ParsedWorkout,
)
from health_report.parsers.utils import (
    validate_numeric,
    validate_date_range,
    pounds_to_kg,
    miles_to_km,
)
from health_report.utils.errors import ParseError
from health_report.utils.logging import get_logger

logger = get_logger("Parser.AppleHealth")


# Mapping of Apple Health quantity type identifiers to standardized metric names
# Format: "HKQuantityTypeIdentifier": ("metric_name", "aggregation_method")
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
    "HKQuantityTypeIdentifierAppleSleepingWristTemperature": ("wrist_temp_delta", "mean"),
    "HKQuantityTypeIdentifierHeartRateRecoveryOneMinute": ("hr_recovery", "mean"),
    "HKQuantityTypeIdentifierHeartRate": ("hr_sample", "mean"),
    "HKQuantityTypeIdentifierBloodPressureSystolic": ("bp_sys", "mean"),
    "HKQuantityTypeIdentifierBloodPressureDiastolic": ("bp_dia", "mean"),
    # Training load
    "HKQuantityTypeIdentifierPhysicalEffort": ("physical_effort", "mean"),
    # Apple Watch Ultra 2 running form metrics (watchOS 9+)
    "HKQuantityTypeIdentifierRunningPower": ("run_power_w", "mean"),
    "HKQuantityTypeIdentifierRunningSpeed": ("run_speed_mps", "mean"),
    "HKQuantityTypeIdentifierRunningCadence": ("run_cadence_spm", "mean"),
    "HKQuantityTypeIdentifierRunningStrideLength": ("run_stride_m", "mean"),
    "HKQuantityTypeIdentifierRunningVerticalOscillation": ("run_vert_osc_cm", "mean"),
    "HKQuantityTypeIdentifierRunningGroundContactTime": ("run_gct_ms", "mean"),
    # Walking quality metrics
    "HKQuantityTypeIdentifierAppleWalkingSteadiness": ("walk_steadiness", "mean"),
    "HKQuantityTypeIdentifierWalkingSpeed": ("walk_speed_mps", "mean"),
    "HKQuantityTypeIdentifierWalkingStepLength": ("walk_step_m", "mean"),
    "HKQuantityTypeIdentifierWalkingAsymmetryPercentage": ("walk_asymmetry", "mean"),
    "HKQuantityTypeIdentifierWalkingDoubleSupportPercentage": ("walk_dbl_support", "mean"),
    "HKQuantityTypeIdentifierStairAscentSpeed": ("stair_up_mps", "mean"),
    "HKQuantityTypeIdentifierStairDescentSpeed": ("stair_dn_mps", "mean"),
    # Wellness / lifestyle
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
SLEEP_INT_MAP = {
    0: "inbed",
    1: "core",
    2: "awake",
    3: "core",
    4: "deep",
    5: "rem",
}

# Workout type labels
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


class AppleHealthParser(DataParser):
    """Parser for Apple Health export data.
    
    Supports parsing from:
    - Direct XML files (export.xml)
    - ZIP archives containing the export
    
    Extracts:
    - Quantity records (heart rate, steps, weight, etc.)
    - Sleep stage data
    - Workout sessions with statistics
    """
    
    def __init__(self):
        """Initialize the Apple Health parser."""
        self._element_count = 0
        self._progress_interval = 300_000
    
    def parse(
        self,
        source_path: str,
        start_date: datetime,
        end_date: datetime
    ) -> Dict[str, List]:
        """Parse Apple Health data from XML file or ZIP archive.
        
        Args:
            source_path: Path to XML file or ZIP archive
            start_date: Start date for data extraction (inclusive)
            end_date: End date for data extraction (inclusive)
            
        Returns:
            Dictionary with keys:
                - 'records': List[ParsedRecord] - Quantity measurements
                - 'sleep': List[ParsedSleepRecord] - Sleep stage data
                - 'workouts': List[ParsedWorkout] - Workout sessions
                
        Raises:
            ParseError: If the file cannot be parsed
        """
        # Validate date range
        validate_date_range(start_date, end_date, source_path, 0)
        
        # Determine if source is ZIP or XML
        path = Path(source_path)
        if not path.exists():
            logger.error(f"File not found: {source_path}")
            raise ParseError(source_path, 0, f"File not found: {source_path}")
        
        logger.info(f"Starting Apple Health XML parsing from {path.name}")
        logger.info(f"Date range: {start_date.date()} to {end_date.date()}")
        
        # Extract XML path from ZIP if needed
        xml_path = self._get_xml_path(source_path)
        
        # Parse the XML
        print(f"🔍 Parsing Apple Health XML from {path.name}...")
        records = []
        sleep_records = []
        workouts = []
        
        self._element_count = 0
        
        try:
            for event, elem in ET.iterparse(xml_path, events=("start",)):
                self._element_count += 1
                
                # Progress indicator
                if self._element_count % self._progress_interval == 0:
                    print(f"   {self._element_count / 1e6:.1f}M elements processed...")
                
                tag = elem.tag
                
                if tag == "Record":
                    # Parse quantity records
                    record = self._parse_record(elem, start_date, end_date, source_path)
                    if record:
                        records.append(record)
                    
                    # Parse sleep records
                    sleep_record = self._parse_sleep_record(elem, start_date, end_date, source_path)
                    if sleep_record:
                        sleep_records.append(sleep_record)
                    
                    # Parse category records (mindful sessions, AFib burden)
                    category_record = self._parse_category_record(elem, start_date, end_date, source_path)
                    if category_record:
                        records.append(category_record)
                    
                    elem.clear()
                
                elif tag == "Workout":
                    workout = self._parse_workout(elem, start_date, end_date, source_path)
                    if workout:
                        workouts.append(workout)
                    elem.clear()
        
        except ET.ParseError as e:
            logger.error(f"XML parsing error at element {self._element_count}: {e}")
            raise ParseError(source_path, 0, f"XML parsing error: {e}")
        
        logger.info(
            f"Parsing complete: {len(records):,} records, "
            f"{len(sleep_records):,} sleep intervals, "
            f"{len(workouts):,} workouts from {self._element_count:,} elements"
        )
        print(
            f"✅ Done ({self._element_count:,} elements). "
            f"Parsed {len(records):,} records, "
            f"{len(sleep_records):,} sleep intervals, "
            f"{len(workouts):,} workouts"
        )
        
        return {
            'records': records,
            'sleep': sleep_records,
            'workouts': workouts,
        }
    
    def _get_xml_path(self, source_path: str) -> str:
        """Get the XML file path, extracting from ZIP if necessary.
        
        Args:
            source_path: Path to XML file or ZIP archive
            
        Returns:
            Path to the XML file
            
        Raises:
            ParseError: If ZIP doesn't contain expected XML file
        """
        path = Path(source_path)
        
        if path.suffix.lower() == '.zip':
            # Extract XML from ZIP
            logger.info(f"Extracting XML from ZIP archive: {path.name}")
            try:
                with zipfile.ZipFile(source_path, 'r') as zip_ref:
                    # Look for export.xml or export_cda.xml
                    xml_files = [
                        name for name in zip_ref.namelist()
                        if name.endswith('.xml') and 'export' in name.lower()
                    ]
                    
                    if not xml_files:
                        logger.error("No export XML file found in ZIP archive")
                        raise ParseError(
                            source_path, 0,
                            "No export XML file found in ZIP archive"
                        )
                    
                    # Prefer export.xml over export_cda.xml
                    xml_file = next(
                        (f for f in xml_files if f.endswith('export.xml')),
                        xml_files[0]
                    )
                    
                    # Extract to temp location
                    extract_dir = path.parent / f"{path.stem}_extracted"
                    extract_dir.mkdir(exist_ok=True)
                    
                    zip_ref.extract(xml_file, extract_dir)
                    logger.info(f"Extracted {xml_file} to {extract_dir}")
                    return str(extract_dir / xml_file)
            
            except zipfile.BadZipFile:
                logger.error(f"Invalid ZIP file: {source_path}")
                raise ParseError(source_path, 0, "Invalid ZIP file")
        
        else:
            # Direct XML file
            return source_path
    
    def _parse_record(
        self,
        elem: ET.Element,
        start_date: datetime,
        end_date: datetime,
        source_file: str
    ) -> Optional[ParsedRecord]:
        """Parse a quantity record element.
        
        Args:
            elem: XML element
            start_date: Start date filter
            end_date: End date filter
            source_file: Source file path for error reporting
            
        Returns:
            ParsedRecord if element matches a known quantity type, None otherwise
        """
        rtype = elem.get("type", "")
        mapping = QUANTITY_RECORDS.get(rtype)
        
        if not mapping:
            return None
        
        metric_name, _ = mapping
        
        try:
            # Parse date (truncate to remove timezone for fromisoformat)
            date_str = elem.get("startDate", "")[:19]
            dt = datetime.fromisoformat(date_str)
            
            # Check date range
            if not (start_date <= dt <= end_date):
                return None
            
            # Parse value
            value = validate_numeric(
                elem.get("value", 0),
                metric_name,
                source_file,
                0,
                allow_negative=False
            )
            
            unit = elem.get("unit", "")
            
            # Unit normalization
            value = self._normalize_unit(metric_name, value, unit)
            
            return ParsedRecord(
                timestamp=dt,
                metric_name=metric_name,
                value=value,
                unit=self._get_standard_unit(metric_name),
                metadata={
                    'source': elem.get("sourceName", ""),
                    'device': elem.get("device", ""),
                }
            )
        
        except (ValueError, TypeError, ParseError):
            # Skip invalid records
            return None
    
    def _parse_sleep_record(
        self,
        elem: ET.Element,
        start_date: datetime,
        end_date: datetime,
        source_file: str
    ) -> Optional[ParsedSleepRecord]:
        """Parse a sleep analysis record element.
        
        Args:
            elem: XML element
            start_date: Start date filter
            end_date: End date filter
            source_file: Source file path for error reporting
            
        Returns:
            ParsedSleepRecord if element is a sleep record, None otherwise
        """
        rtype = elem.get("type", "")
        
        if rtype != "HKCategoryTypeIdentifierSleepAnalysis":
            return None
        
        try:
            # Parse dates (truncate to remove timezone for fromisoformat)
            start_str = elem.get("startDate", "")[:19]
            end_str = elem.get("endDate", "")[:19]
            
            dt_start = datetime.fromisoformat(start_str)
            dt_end = datetime.fromisoformat(end_str)
            
            # Check date range
            if not (start_date <= dt_start <= end_date):
                return None
            
            # Parse sleep stage
            raw_val = elem.get("value", "")
            stage = SLEEP_VALUE_MAP.get(raw_val)
            
            if stage is None:
                # Try integer fallback
                try:
                    stage = SLEEP_INT_MAP.get(int(float(raw_val)), "core")
                except (ValueError, TypeError):
                    stage = "core"
            
            # Calculate duration
            duration_min = (dt_end - dt_start).total_seconds() / 60.0
            
            return ParsedSleepRecord(
                start_time=dt_start,
                end_time=dt_end,
                stage=stage,
                duration_min=duration_min
            )
        
        except (ValueError, TypeError, ParseError):
            # Skip invalid records
            return None
    
    def _parse_category_record(
        self,
        elem: ET.Element,
        start_date: datetime,
        end_date: datetime,
        source_file: str
    ) -> Optional[ParsedRecord]:
        """Parse category records (mindful sessions, AFib burden).
        
        Args:
            elem: XML element
            start_date: Start date filter
            end_date: End date filter
            source_file: Source file path for error reporting
            
        Returns:
            ParsedRecord if element is a supported category type, None otherwise
        """
        rtype = elem.get("type", "")
        
        try:
            # AFib burden
            if rtype == "HKCategoryTypeIdentifierAtrialFibrillationBurden":
                date_str = elem.get("startDate", "")[:19]
                dt = datetime.fromisoformat(date_str)
                
                if not (start_date <= dt <= end_date):
                    return None
                
                value = validate_numeric(
                    elem.get("value", 0),
                    "afib_burden",
                    source_file,
                    0,
                    allow_negative=False
                )
                
                return ParsedRecord(
                    timestamp=dt,
                    metric_name="afib_burden",
                    value=value,
                    unit="percent",
                    metadata={'source': elem.get("sourceName", "")}
                )
            
            # Mindful sessions
            elif rtype == "HKCategoryTypeIdentifierMindfulSession":
                start_str = elem.get("startDate", "")[:19]
                end_str = elem.get("endDate", "")[:19]
                
                dt_start = datetime.fromisoformat(start_str)
                dt_end = datetime.fromisoformat(end_str)
                
                if not (start_date <= dt_start <= end_date):
                    return None
                
                duration_min = (dt_end - dt_start).total_seconds() / 60.0
                
                return ParsedRecord(
                    timestamp=dt_start,
                    metric_name="mindful_min",
                    value=duration_min,
                    unit="minutes",
                    metadata={'source': elem.get("sourceName", "")}
                )
        
        except (ValueError, TypeError, ParseError):
            # Skip invalid records
            pass
        
        return None
    
    def _parse_workout(
        self,
        elem: ET.Element,
        start_date: datetime,
        end_date: datetime,
        source_file: str
    ) -> Optional[ParsedWorkout]:
        """Parse a workout element.
        
        Args:
            elem: XML element
            start_date: Start date filter
            end_date: End date filter
            source_file: Source file path for error reporting
            
        Returns:
            ParsedWorkout if element is valid, None otherwise
        """
        try:
            # Parse workout type
            wtype = elem.get("workoutActivityType", "")
            workout_type = WORKOUT_LABELS.get(
                wtype,
                wtype.replace("HKWorkoutActivityType", "")
            )
            
            # Parse date (truncate to remove timezone for fromisoformat)
            date_str = elem.get("startDate", "")[:19]
            dt = datetime.fromisoformat(date_str)
            
            # Check date range
            if not (start_date <= dt <= end_date):
                return None
            
            # Parse basic metrics
            duration_min = float(elem.get("duration", 0) or 0)
            calories = float(elem.get("totalEnergyBurned", 0) or 0)
            distance_km = float(elem.get("totalDistance", 0) or 0)
            
            # Parse workout statistics
            stats = {}
            for ws in elem.findall("WorkoutStatistics"):
                ws_type = ws.get("type", "")
                
                if ws_type == "HKQuantityTypeIdentifierHeartRate":
                    try:
                        stats['hr_avg'] = float(ws.get("average", 0) or 0)
                        stats['hr_max'] = float(ws.get("maximum", 0) or 0)
                    except (ValueError, TypeError):
                        pass
                
                elif ws_type == "HKQuantityTypeIdentifierRunningPower":
                    try:
                        stats['run_power_w'] = float(ws.get("average", 0) or 0)
                    except (ValueError, TypeError):
                        pass
                
                elif ws_type == "HKQuantityTypeIdentifierRunningCadence":
                    try:
                        stats['run_cadence'] = float(ws.get("average", 0) or 0)
                    except (ValueError, TypeError):
                        pass
            
            # Parse metadata entries
            for me in elem.findall("MetadataEntry"):
                key = me.get("key", "")
                value = me.get("value", "")
                
                if key == "HKAverageMETs":
                    try:
                        stats['avg_mets'] = float(value.split()[0])
                    except (ValueError, TypeError, IndexError):
                        pass
                
                elif key == "HKElevationAscended":
                    try:
                        # Convert cm to meters
                        stats['elev_asc_m'] = float(value.split()[0]) / 100.0
                    except (ValueError, TypeError, IndexError):
                        pass
            
            return ParsedWorkout(
                start_time=dt,
                workout_type=workout_type,
                duration_min=duration_min,
                calories=calories,
                distance_km=distance_km if distance_km > 0 else None,
                stats=stats
            )
        
        except (ValueError, TypeError, ParseError):
            # Skip invalid workouts
            return None
    
    def _normalize_unit(self, metric_name: str, value: float, unit: str) -> float:
        """Normalize value to standard unit.
        
        Args:
            metric_name: Name of the metric
            value: Original value
            unit: Original unit
            
        Returns:
            Normalized value in standard unit
        """
        # Weight conversions
        if metric_name in ("weight_kg", "lean_mass_kg", "muscle_mass_kg", "bone_mass_kg") and unit == "lb":
            return pounds_to_kg(value)
        
        # Percentage conversions (convert from 0-100 to 0-1)
        if metric_name in ("body_fat_pct", "water_pct", "spo2") and value > 1:
            return value / 100.0
        
        # Distance conversions
        if metric_name == "distance_km" and "mi" in unit:
            return miles_to_km(value)
        
        # Waist circumference (inches to cm)
        if metric_name == "waist_cm" and "in" in unit:
            return value * 2.54
        
        return value
    
    def _get_standard_unit(self, metric_name: str) -> str:
        """Get the standard unit for a metric.
        
        Args:
            metric_name: Name of the metric
            
        Returns:
            Standard unit string
        """
        # Define standard units for each metric
        unit_map = {
            'weight_kg': 'kg',
            'lean_mass_kg': 'kg',
            'muscle_mass_kg': 'kg',
            'bone_mass_kg': 'kg',
            'body_fat_pct': 'percent',
            'water_pct': 'percent',
            'bmi': 'count',
            'waist_cm': 'cm',
            'visceral_fat': 'count',
            'rhr': 'bpm',
            'hrv': 'ms',
            'vo2max': 'ml/kg/min',
            'spo2': 'percent',
            'resp_rate': 'breaths/min',
            'wrist_temp_delta': 'degC',
            'hr_recovery': 'bpm',
            'hr_sample': 'bpm',
            'bp_sys': 'mmHg',
            'bp_dia': 'mmHg',
            'physical_effort': 'count',
            'run_power_w': 'W',
            'run_speed_mps': 'm/s',
            'run_cadence_spm': 'steps/min',
            'run_stride_m': 'm',
            'run_vert_osc_cm': 'cm',
            'run_gct_ms': 'ms',
            'walk_steadiness': 'percent',
            'walk_speed_mps': 'm/s',
            'walk_step_m': 'm',
            'walk_asymmetry': 'percent',
            'walk_dbl_support': 'percent',
            'stair_up_mps': 'm/s',
            'stair_dn_mps': 'm/s',
            'daylight_min': 'min',
            'dive_depth_m': 'm',
            'water_temp_c': 'degC',
            'dist_cycling_km': 'km',
            'active_cal': 'kcal',
            'bmr_cal': 'kcal',
            'steps': 'count',
            'distance_km': 'km',
            'flights': 'count',
            'exercise_min': 'min',
            'stand_min': 'min',
            'noise_db': 'dB',
            'headphone_db': 'dB',
        }
        
        # Add segmental body composition units
        for prefix in ['seg_muscle_', 'seg_fat_']:
            for suffix in ['l_arm', 'r_arm', 'l_leg', 'r_leg', 'trunk']:
                unit_map[f'{prefix}{suffix}'] = 'kg'
        
        return unit_map.get(metric_name, 'unknown')
    
    def validate(self, source_path: str) -> tuple[bool, Optional[str]]:
        """Validate that source file is readable and in expected format.
        
        Args:
            source_path: Path to XML file or ZIP archive
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        path = Path(source_path)
        
        # Check file exists
        if not path.exists():
            return False, f"File not found: {source_path}"
        
        # Check file extension
        if path.suffix.lower() not in ['.xml', '.zip']:
            return False, f"Invalid file type: {path.suffix}. Expected .xml or .zip"
        
        # For ZIP files, check contents
        if path.suffix.lower() == '.zip':
            try:
                with zipfile.ZipFile(source_path, 'r') as zip_ref:
                    xml_files = [
                        name for name in zip_ref.namelist()
                        if name.endswith('.xml') and 'export' in name.lower()
                    ]
                    
                    if not xml_files:
                        return False, "No export XML file found in ZIP archive"
            
            except zipfile.BadZipFile:
                return False, "Invalid ZIP file"
        
        # For XML files, check basic structure
        else:
            try:
                # Try to parse the first few elements
                for i, (event, elem) in enumerate(ET.iterparse(source_path, events=("start",))):
                    if i > 10:  # Just check first few elements
                        break
                    
                    if elem.tag == "HealthData":
                        return True, None
                    
                    elem.clear()
                
                return False, "File does not appear to be an Apple Health export (missing HealthData root)"
            
            except ET.ParseError as e:
                return False, f"XML parsing error: {e}"
        
        return True, None
    
    @property
    def supported_metrics(self) -> List[str]:
        """Return list of metric names this parser can provide.
        
        Returns:
            List of standardized metric names
        """
        # Extract metric names from QUANTITY_RECORDS
        metrics = [metric_name for metric_name, _ in QUANTITY_RECORDS.values()]
        
        # Add category metrics
        metrics.extend(['afib_burden', 'mindful_min'])
        
        return sorted(set(metrics))
