"""Fitbod CSV parser.

This module implements parsing of Fitbod workout export data from CSV files.
"""

import csv
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from health_report.parsers.base import DataParser, ParsedWorkout
from health_report.parsers.utils import validate_numeric, validate_date_range
from health_report.utils.errors import ParseError
from health_report.utils.logging import get_logger

logger = get_logger("Parser.Fitbod")


# Exercise keyword mapping for muscle group classification
# Uses longest-match wins to resolve ambiguity (e.g. "hamstring curl" beats "curl")
EXERCISE_KEYWORDS = {
    "Quads": [
        "squat", "leg press", "leg extension", "hack squat", "front squat",
        "goblet squat", "sumo squat", "bulgarian split squat", "split squat",
        "lunge", "walking lunge", "reverse lunge", "curtsy lunge", "step up",
        "sissy squat", "wall sit", "box squat", "zercher squat", "pistol squat",
        "single leg squat", "cyclist squat", "quad extension",
    ],
    "Hamstrings": [
        "romanian deadlift", "stiff leg deadlift", "straight leg deadlift", "rdl",
        "hamstring curl", "leg curl", "lying leg curl", "seated leg curl",
        "nordic hamstring curl", "nordic curl", "glute ham raise", "ghr",
        "good morning", "hip hinge", "cable pull through", "single leg rdl",
        "single-leg rdl",
    ],
    "Glutes": [
        "hip thrust", "glute bridge", "single leg hip thrust", "barbell glute bridge",
        "cable kickback", "donkey kick", "fire hydrant", "clamshell",
        "hip abduction", "abductor machine", "sumo deadlift", "cable hip extension",
    ],
    "Calves": [
        "calf raise", "standing calf raise", "seated calf raise", "donkey calf raise",
        "calf press", "single leg calf", "tibialis raise", "calf extension",
    ],
    "Chest": [
        "bench press", "chest press", "push up", "push-up", "pushup",
        "chest fly", "cable fly", "pec fly", "pec deck", "pec minor",
        "incline press", "incline bench press", "incline dumbbell press",
        "decline press", "decline bench", "dumbbell chest press", "dip",
        "svend press", "cable crossover", "floor press", "dumbbell fly",
        "flat fly", "low cable fly", "high cable fly", "chest dip", "landmine press",
    ],
    "Back": [
        "deadlift", "pull up", "pullup", "chin up", "chinup", "pull-up", "chin-up",
        "lat pulldown", "seated row", "cable row", "barbell row", "dumbbell row",
        "chest supported row", "t-bar row", "t bar row", "tbar row", "seal row",
        "meadows row", "kroc row", "pendlay row", "inverted row", "face pull",
        "back extension", "hyperextension", "good morning", "straight arm pulldown",
        "single arm row", "one arm row", "rack pull", "block pull", "deficit deadlift",
        "trap bar deadlift", "hex bar deadlift", "cable pullover", "dumbbell pullover",
        "row",
    ],
    "Shoulders": [
        "overhead press", "ohp", "military press", "shoulder press", "arnold press",
        "push press", "lateral raise", "side raise", "side lateral raise",
        "front raise", "cable lateral raise", "machine lateral raise", "rear delt",
        "rear fly", "reverse fly", "band pull apart", "face pull", "upright row",
        "high pull", "pike push up", "handstand push up", "log press", "shrug",
        "barbell shrug", "dumbbell shrug", "farmer walk", "farmer carry",
    ],
    "Biceps": [
        "bicep curl", "barbell curl", "dumbbell curl", "hammer curl", "preacher curl",
        "concentration curl", "cable curl", "incline curl", "spider curl",
        "machine curl", "reverse curl", "zottman curl", "21s", "ez bar curl",
        "ez-bar curl", "cross body curl",
    ],
    "Triceps": [
        "skull crusher", "lying tricep extension", "close grip bench press",
        "close-grip bench", "cgbp", "tricep pushdown", "tricep extension",
        "overhead tricep extension", "cable pushdown", "rope pushdown",
        "bar pushdown", "tricep kickback", "jm press", "tricep dip",
        "diamond push up", "tricep", "triceps",
    ],
    "Core": [
        "plank", "side plank", "ab wheel", "ab rollout", "crunch", "sit up",
        "sit-up", "situp", "leg raise", "hanging leg raise", "hanging knee raise",
        "russian twist", "dead bug", "pallof press", "cable crunch", "rollout",
        "dragon flag", "hollow hold", "hollow body", "v up", "v-up", "toe touch",
        "bicycle crunch", "mountain climber", "wood chop", "woodchop", "cable twist",
        "oblique crunch", "ab", "core", "flutter kick",
    ],
    "Cardio": [
        "treadmill", "stationary bike", "rowing machine", "row machine", "elliptical",
        "stairmaster", "stair climber", "jump rope", "box jump", "jumping jack",
        "sprint intervals", "battle rope", "sled push", "sled pull", "prowler",
        "air bike", "assault bike", "skipping", "hiit", "cardio",
    ],
    "Full Body": [
        "clean", "power clean", "hang clean", "snatch", "hang snatch",
        "clean and jerk", "thruster", "kettlebell swing", "kettlebell clean",
        "turkish get up", "tgu", "bear complex", "man maker", "renegade row",
        "devil press", "burpee",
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

# Workout type mapping for standardization
WORKOUT_TYPE_MAP = {
    "strength": "Strength Training",
    "functional": "Functional Training",
    "hiit": "HIIT",
    "cardio": "Cardio",
}


class FitbodParser(DataParser):
    """Parser for Fitbod workout export data.
    
    Supports parsing from CSV files exported from the Fitbod app.
    
    Extracts:
    - Workout sessions with exercise details
    - Sets, reps, weight, and volume data
    - Exercise classification into muscle groups
    """
    
    def __init__(self):
        """Initialize the Fitbod parser."""
        pass
    
    def parse(
        self,
        source_path: str,
        start_date: datetime,
        end_date: datetime
    ) -> Dict[str, List]:
        """Parse Fitbod data from CSV file.
        
        Args:
            source_path: Path to CSV file
            start_date: Start date for data extraction (inclusive)
            end_date: End date for data extraction (inclusive)
            
        Returns:
            Dictionary with keys:
                - 'records': List[ParsedRecord] - Empty (Fitbod doesn't provide quantity records)
                - 'sleep': List[ParsedSleepRecord] - Empty (Fitbod doesn't provide sleep data)
                - 'workouts': List[ParsedWorkout] - Workout sessions
                
        Raises:
            ParseError: If the file cannot be parsed
        """
        # Validate date range
        validate_date_range(start_date, end_date, source_path, 0)
        
        # Check file exists
        path = Path(source_path)
        if not path.exists():
            logger.error(f"File not found: {source_path}")
            raise ParseError(source_path, 0, f"File not found: {source_path}")
        
        logger.info(f"Starting Fitbod CSV parsing from {path.name}")
        logger.info(f"Date range: {start_date.date()} to {end_date.date()}")
        
        print(f"💪 Parsing Fitbod CSV from {path.name}...")
        
        workouts = []
        line_number = 0
        
        try:
            with open(source_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                # Normalize column names (strip whitespace)
                if reader.fieldnames:
                    reader.fieldnames = [col.strip() for col in reader.fieldnames]
                
                # Group sets by workout session (date + time)
                workout_sessions = {}
                
                for row in reader:
                    line_number += 1
                    
                    try:
                        # Parse the workout set
                        workout_set = self._parse_row(row, start_date, end_date, source_path, line_number)
                        
                        if workout_set is None:
                            continue
                        
                        # Group by date to create workout sessions
                        date_key = workout_set['date'].date()
                        
                        if date_key not in workout_sessions:
                            workout_sessions[date_key] = []
                        
                        workout_sessions[date_key].append(workout_set)
                    
                    except (ValueError, KeyError) as e:
                        # Skip invalid rows
                        continue
                
                # Convert grouped sets into ParsedWorkout objects
                for date_key, sets in workout_sessions.items():
                    workout = self._create_workout_from_sets(sets)
                    if workout:
                        workouts.append(workout)
        
        except FileNotFoundError:
            logger.error(f"File not found: {source_path}")
            raise ParseError(source_path, 0, f"File not found: {source_path}")
        except csv.Error as e:
            logger.error(f"CSV parsing error at line {line_number}: {e}")
            raise ParseError(source_path, line_number, f"CSV parsing error: {e}")
        
        total_sets = sum(len(sets) for sets in workout_sessions.values()) if workout_sessions else 0
        logger.info(
            f"Parsing complete: {len(workouts):,} workout sessions from {total_sets:,} sets"
        )
        print(
            f"✅ Done. Parsed {len(workouts):,} workout sessions "
            f"from {total_sets:,} sets"
        )
        
        return {
            'records': [],
            'sleep': [],
            'workouts': workouts,
        }
    
    def _parse_row(
        self,
        row: Dict[str, str],
        start_date: datetime,
        end_date: datetime,
        source_file: str,
        line_number: int
    ) -> Optional[Dict]:
        """Parse a single CSV row into a workout set.
        
        Args:
            row: CSV row as dictionary
            start_date: Start date filter
            end_date: End date filter
            source_file: Source file path for error reporting
            line_number: Line number for error reporting
            
        Returns:
            Dictionary with set data, or None if row should be skipped
        """
        # Normalize column names (handle variations)
        column_map = {
            'Exercise Name': 'exercise',
            'Exercise': 'exercise',
            'Weight(kg)': 'weight_kg',
            'Weight (kg)': 'weight_kg',
            'Reps': 'reps',
            'Duration(s)': 'duration_s',
            'Duration (s)': 'duration_s',
            'isWarmup': 'warmup',
            'Warmup': 'warmup',
            'Note': 'note',
            'Date': 'date',
            'Distance(m)': 'distance_m',
            'Distance (m)': 'distance_m',
        }
        
        # Map columns
        normalized_row = {}
        for key, value in row.items():
            mapped_key = column_map.get(key, key.lower().replace(' ', '_'))
            normalized_row[mapped_key] = value
        
        # Parse date
        date_str = normalized_row.get('date', '')
        if not date_str:
            return None
        
        try:
            # Try parsing with timezone info first, then without
            if 'T' in date_str or '+' in date_str or 'Z' in date_str:
                # ISO format with possible timezone
                # Handle both "2024-01-15T10:30:00+00:00" and "2024-01-15 10:30:00 +0000"
                date_str_clean = date_str.replace('Z', '+00:00')
                # Handle space before timezone (e.g., "2024-01-15 10:30:00 +0000")
                if ' +' in date_str_clean or ' -' in date_str_clean:
                    # Split on last space and rejoin without space
                    parts = date_str_clean.rsplit(' ', 1)
                    if len(parts) == 2:
                        date_str_clean = parts[0] + parts[1]
                
                dt = datetime.fromisoformat(date_str_clean)
                # Remove timezone info for consistency
                dt = dt.replace(tzinfo=None)
            else:
                # Simple date format
                dt = datetime.strptime(date_str, '%Y-%m-%d')
        except (ValueError, TypeError) as e:
            logger.debug(f"Failed to parse date '{date_str}': {e}")
            return None
        
        # Check date range
        if not (start_date <= dt <= end_date):
            return None
        
        # Parse exercise name
        exercise = normalized_row.get('exercise', '').strip()
        if not exercise:
            return None
        
        # Parse numeric values
        weight_kg = validate_numeric(
            normalized_row.get('weight_kg', 0),
            'weight_kg',
            source_file,
            line_number,
            allow_negative=False
        )
        
        reps = validate_numeric(
            normalized_row.get('reps', 0),
            'reps',
            source_file,
            line_number,
            allow_negative=False
        )
        
        duration_s = validate_numeric(
            normalized_row.get('duration_s', 0),
            'duration_s',
            source_file,
            line_number,
            allow_negative=False
        )
        
        # Check if warmup set
        warmup_str = str(normalized_row.get('warmup', '')).lower()
        is_warmup = warmup_str in ['true', '1', 'yes']
        
        # Skip warmup sets
        if is_warmup:
            return None
        
        # Calculate volume (weight × reps)
        volume_kg = weight_kg * reps
        
        # Calculate estimated 1RM using Epley formula
        # e1RM = weight × (1 + reps/30)
        # Only valid for 1-36 reps
        if weight_kg > 0 and 0 < reps < 37:
            e1rm = weight_kg * (1 + reps / 30)
        else:
            e1rm = weight_kg
        
        # Classify exercise into muscle group
        muscle_group = self._classify_exercise(exercise)
        
        return {
            'date': dt,
            'exercise': exercise,
            'weight_kg': weight_kg,
            'reps': reps,
            'duration_s': duration_s,
            'volume_kg': volume_kg,
            'e1rm': e1rm,
            'muscle_group': muscle_group,
            'note': normalized_row.get('note', ''),
        }
    
    def _classify_exercise(self, exercise_name: str) -> str:
        """Classify an exercise into a muscle group.
        
        Uses longest-match wins to resolve ambiguity (e.g. "hamstring curl"
        beats "curl" → correctly assigns Hamstrings, not Biceps).
        
        Args:
            exercise_name: Name of the exercise
            
        Returns:
            Muscle group name
        """
        name_lower = exercise_name.lower().strip()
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
    
    def _create_workout_from_sets(self, sets: List[Dict]) -> Optional[ParsedWorkout]:
        """Create a ParsedWorkout from a list of sets.
        
        Args:
            sets: List of workout set dictionaries
            
        Returns:
            ParsedWorkout object, or None if invalid
        """
        if not sets:
            return None
        
        # Use the earliest timestamp as workout start time
        start_time = min(s['date'] for s in sets)
        
        # Calculate total duration (sum of all set durations)
        total_duration_s = sum(s['duration_s'] for s in sets)
        duration_min = total_duration_s / 60.0
        
        # Estimate calories (rough approximation: 5 cal per minute of strength training)
        # This is a placeholder - Fitbod CSV doesn't provide calorie data
        calories = duration_min * 5.0
        
        # Determine workout type based on exercises
        muscle_groups = set(s['muscle_group'] for s in sets)
        if 'Cardio' in muscle_groups:
            workout_type = 'Cardio'
        elif 'Full Body' in muscle_groups or len(muscle_groups) >= 3:
            workout_type = 'Full Body'
        else:
            workout_type = 'Strength Training'
        
        # Aggregate statistics
        total_volume = sum(s['volume_kg'] for s in sets)
        max_e1rm = max(s['e1rm'] for s in sets) if sets else 0
        unique_exercises = len(set(s['exercise'] for s in sets))
        
        stats = {
            'total_volume_kg': total_volume,
            'max_e1rm': max_e1rm,
            'unique_exercises': unique_exercises,
            'total_sets': len(sets),
            'muscle_groups': list(muscle_groups),
        }
        
        return ParsedWorkout(
            start_time=start_time,
            workout_type=workout_type,
            duration_min=duration_min,
            calories=calories,
            distance_km=None,  # Fitbod doesn't track distance
            stats=stats
        )
    
    def validate(self, source_path: str) -> tuple[bool, Optional[str]]:
        """Validate that source file is readable and in expected format.
        
        Args:
            source_path: Path to CSV file
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        path = Path(source_path)
        
        # Check file exists
        if not path.exists():
            return False, f"File not found: {source_path}"
        
        # Check file extension
        if path.suffix.lower() != '.csv':
            return False, f"Invalid file type: {path.suffix}. Expected .csv"
        
        # Check CSV structure
        try:
            with open(source_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                # Check for required columns
                if not reader.fieldnames:
                    return False, "CSV file has no headers"
                
                # Normalize column names
                fieldnames = [col.strip() for col in reader.fieldnames]
                
                # Check for at least one of the expected column patterns
                has_exercise = any(
                    col in fieldnames
                    for col in ['Exercise Name', 'Exercise', 'exercise']
                )
                has_date = any(
                    col in fieldnames
                    for col in ['Date', 'date']
                )
                
                if not has_exercise:
                    return False, "CSV file missing 'Exercise' or 'Exercise Name' column"
                
                if not has_date:
                    return False, "CSV file missing 'Date' column"
                
                # Try to read first row to ensure it's parseable
                try:
                    first_row = next(reader, None)
                    if first_row is None:
                        return False, "CSV file is empty"
                except csv.Error as e:
                    return False, f"CSV parsing error: {e}"
        
        except Exception as e:
            return False, f"Error reading file: {e}"
        
        return True, None
    
    @property
    def supported_metrics(self) -> List[str]:
        """Return list of metric names this parser can provide.
        
        Returns:
            List of standardized metric names
        """
        # Fitbod provides workout data but not daily quantity metrics
        # The metrics are embedded in workout stats
        return [
            'workout_volume_kg',
            'workout_e1rm',
            'workout_sets',
            'workout_exercises',
        ]
