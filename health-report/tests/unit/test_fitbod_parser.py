"""Unit tests for Fitbod parser."""

import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from health_report.parsers.fitbod import FitbodParser
from health_report.parsers.base import ParsedWorkout
from health_report.utils.errors import ParseError


class TestFitbodParser:
    """Test suite for FitbodParser."""
    
    def test_parser_initialization(self):
        """Test that parser can be initialized."""
        parser = FitbodParser()
        assert parser is not None
    
    def test_supported_metrics(self):
        """Test that parser returns list of supported metrics."""
        parser = FitbodParser()
        metrics = parser.supported_metrics
        
        assert isinstance(metrics, list)
        assert len(metrics) > 0
        assert 'workout_volume_kg' in metrics
        assert 'workout_e1rm' in metrics
    
    def test_validate_nonexistent_file(self):
        """Test validation fails for nonexistent file."""
        parser = FitbodParser()
        is_valid, error = parser.validate("/nonexistent/file.csv")
        
        assert is_valid is False
        assert "not found" in error.lower()
    
    def test_validate_invalid_extension(self):
        """Test validation fails for invalid file extension."""
        parser = FitbodParser()
        
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            temp_path = f.name
        
        try:
            is_valid, error = parser.validate(temp_path)
            assert is_valid is False
            assert "invalid file type" in error.lower()
        finally:
            Path(temp_path).unlink()
    
    def test_validate_valid_csv_structure(self):
        """Test validation succeeds for valid CSV structure."""
        parser = FitbodParser()
        
        # Create a minimal valid Fitbod CSV
        csv_content = """Date,Exercise,Weight (kg),Reps,Duration (s),Warmup
2024-01-15T10:00:00,Barbell Squat,100,10,0,false
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".csv", delete=False) as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            is_valid, error = parser.validate(temp_path)
            assert is_valid is True
            assert error is None
        finally:
            Path(temp_path).unlink()
    
    def test_validate_missing_required_columns(self):
        """Test validation fails when required columns are missing."""
        parser = FitbodParser()
        
        # CSV without Exercise column
        csv_content = """Date,Weight (kg),Reps
2024-01-15T10:00:00,100,10
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".csv", delete=False) as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            is_valid, error = parser.validate(temp_path)
            assert is_valid is False
            assert "exercise" in error.lower()
        finally:
            Path(temp_path).unlink()
    
    def test_parse_basic_workout(self):
        """Test parsing a basic workout session."""
        parser = FitbodParser()
        
        csv_content = """Date,Exercise,Weight (kg),Reps,Duration (s),Warmup
2024-01-15T10:00:00,Barbell Squat,100,10,0,false
2024-01-15T10:05:00,Barbell Squat,100,10,0,false
2024-01-15T10:10:00,Barbell Squat,100,8,0,false
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".csv", delete=False) as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            result = parser.parse(
                temp_path,
                datetime(2024, 1, 1),
                datetime(2024, 12, 31)
            )
            
            assert 'records' in result
            assert 'sleep' in result
            assert 'workouts' in result
            
            # Fitbod doesn't provide records or sleep
            assert len(result['records']) == 0
            assert len(result['sleep']) == 0
            
            # Should have one workout session
            workouts = result['workouts']
            assert len(workouts) == 1
            
            workout = workouts[0]
            assert workout.workout_type == 'Strength Training'
            assert workout.start_time.year == 2024
            assert workout.start_time.month == 1
            assert workout.start_time.day == 15
            
            # Check stats
            assert 'total_volume_kg' in workout.stats
            assert workout.stats['total_volume_kg'] == 2800  # (100*10 + 100*10 + 100*8)
            assert workout.stats['total_sets'] == 3
        
        finally:
            Path(temp_path).unlink()
    
    def test_parse_multiple_exercises(self):
        """Test parsing workout with multiple exercises."""
        parser = FitbodParser()
        
        csv_content = """Date,Exercise,Weight (kg),Reps,Duration (s),Warmup
2024-01-15T10:00:00,Barbell Squat,100,10,0,false
2024-01-15T10:05:00,Bench Press,80,12,0,false
2024-01-15T10:10:00,Deadlift,120,8,0,false
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".csv", delete=False) as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            result = parser.parse(
                temp_path,
                datetime(2024, 1, 1),
                datetime(2024, 12, 31)
            )
            
            workouts = result['workouts']
            assert len(workouts) == 1
            
            workout = workouts[0]
            assert workout.stats['unique_exercises'] == 3
            assert workout.stats['total_sets'] == 3
            
            # Should be classified as Full Body (multiple muscle groups)
            assert workout.workout_type in ['Full Body', 'Strength Training']
        
        finally:
            Path(temp_path).unlink()
    
    def test_parse_warmup_sets_excluded(self):
        """Test that warmup sets are excluded from parsing."""
        parser = FitbodParser()
        
        csv_content = """Date,Exercise,Weight (kg),Reps,Duration (s),Warmup
2024-01-15T10:00:00,Barbell Squat,50,10,0,true
2024-01-15T10:05:00,Barbell Squat,100,10,0,false
2024-01-15T10:10:00,Barbell Squat,100,8,0,false
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".csv", delete=False) as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            result = parser.parse(
                temp_path,
                datetime(2024, 1, 1),
                datetime(2024, 12, 31)
            )
            
            workouts = result['workouts']
            assert len(workouts) == 1
            
            workout = workouts[0]
            # Should only count non-warmup sets
            assert workout.stats['total_sets'] == 2
            # Volume should exclude warmup set
            assert workout.stats['total_volume_kg'] == 1800  # (100*10 + 100*8)
        
        finally:
            Path(temp_path).unlink()
    
    def test_parse_date_range_filtering(self):
        """Test that date range filtering works correctly."""
        parser = FitbodParser()
        
        csv_content = """Date,Exercise,Weight (kg),Reps,Duration (s),Warmup
2024-01-15T10:00:00,Barbell Squat,100,10,0,false
2024-06-15T10:00:00,Bench Press,80,12,0,false
2024-12-15T10:00:00,Deadlift,120,8,0,false
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".csv", delete=False) as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            # Parse only June data
            result = parser.parse(
                temp_path,
                datetime(2024, 6, 1),
                datetime(2024, 6, 30)
            )
            
            workouts = result['workouts']
            assert len(workouts) == 1
            assert workouts[0].start_time.month == 6
        
        finally:
            Path(temp_path).unlink()
    
    def test_parse_multiple_workout_sessions(self):
        """Test parsing multiple workout sessions on different days."""
        parser = FitbodParser()
        
        csv_content = """Date,Exercise,Weight (kg),Reps,Duration (s),Warmup
2024-01-15T10:00:00,Barbell Squat,100,10,0,false
2024-01-15T10:05:00,Bench Press,80,12,0,false
2024-01-16T10:00:00,Deadlift,120,8,0,false
2024-01-16T10:05:00,Pull Up,0,10,0,false
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".csv", delete=False) as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            result = parser.parse(
                temp_path,
                datetime(2024, 1, 1),
                datetime(2024, 12, 31)
            )
            
            workouts = result['workouts']
            assert len(workouts) == 2
            
            # Check first workout
            workout1 = next(w for w in workouts if w.start_time.day == 15)
            assert workout1.stats['total_sets'] == 2
            
            # Check second workout
            workout2 = next(w for w in workouts if w.start_time.day == 16)
            assert workout2.stats['total_sets'] == 2
        
        finally:
            Path(temp_path).unlink()
    
    def test_classify_exercise_quads(self):
        """Test exercise classification for quad exercises."""
        parser = FitbodParser()
        
        assert parser._classify_exercise("Barbell Squat") == "Quads"
        assert parser._classify_exercise("Leg Press") == "Quads"
        assert parser._classify_exercise("Bulgarian Split Squat") == "Quads"
    
    def test_classify_exercise_chest(self):
        """Test exercise classification for chest exercises."""
        parser = FitbodParser()
        
        assert parser._classify_exercise("Bench Press") == "Chest"
        assert parser._classify_exercise("Incline Dumbbell Press") == "Chest"
        assert parser._classify_exercise("Push Up") == "Chest"
    
    def test_classify_exercise_back(self):
        """Test exercise classification for back exercises."""
        parser = FitbodParser()
        
        assert parser._classify_exercise("Deadlift") == "Back"
        assert parser._classify_exercise("Pull Up") == "Back"
        assert parser._classify_exercise("Barbell Row") == "Back"
    
    def test_classify_exercise_arms(self):
        """Test exercise classification for arm exercises (canonical grouping)."""
        parser = FitbodParser()
        
        # Biceps should be canonically grouped as Arms
        assert parser._classify_exercise("Barbell Curl") == "Arms"
        assert parser._classify_exercise("Hammer Curl") == "Arms"
        
        # Triceps should be canonically grouped as Arms
        assert parser._classify_exercise("Skull Crusher") == "Arms"
        assert parser._classify_exercise("Tricep Pushdown") == "Arms"
    
    def test_classify_exercise_longest_match_wins(self):
        """Test that longest keyword match wins for ambiguous exercises."""
        parser = FitbodParser()
        
        # "Hamstring Curl" should match "hamstring curl" (Hamstrings)
        # not just "curl" (Biceps)
        assert parser._classify_exercise("Hamstring Curl") == "Hamstrings"
        assert parser._classify_exercise("Lying Leg Curl") == "Hamstrings"
        
        # "Bicep Curl" should match "bicep curl" (Biceps -> Arms)
        assert parser._classify_exercise("Bicep Curl") == "Arms"
    
    def test_classify_exercise_unknown(self):
        """Test exercise classification for unknown exercises."""
        parser = FitbodParser()
        
        assert parser._classify_exercise("Unknown Exercise XYZ") == "Other"
        assert parser._classify_exercise("Custom Movement") == "Other"
    
    def test_parse_e1rm_calculation(self):
        """Test estimated 1RM calculation."""
        parser = FitbodParser()
        
        csv_content = """Date,Exercise,Weight (kg),Reps,Duration (s),Warmup
2024-01-15T10:00:00,Bench Press,100,10,0,false
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".csv", delete=False) as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            result = parser.parse(
                temp_path,
                datetime(2024, 1, 1),
                datetime(2024, 12, 31)
            )
            
            workouts = result['workouts']
            workout = workouts[0]
            
            # e1RM = weight * (1 + reps/30)
            # e1RM = 100 * (1 + 10/30) = 100 * 1.333... ≈ 133.33
            assert 'max_e1rm' in workout.stats
            assert 133 < workout.stats['max_e1rm'] < 134
        
        finally:
            Path(temp_path).unlink()
    
    def test_parse_column_name_variations(self):
        """Test parsing with different column name variations."""
        parser = FitbodParser()
        
        # Test with "Exercise Name" instead of "Exercise"
        csv_content = """Date,Exercise Name,Weight(kg),Reps,Duration(s),isWarmup
2024-01-15T10:00:00,Barbell Squat,100,10,0,false
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".csv", delete=False) as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            result = parser.parse(
                temp_path,
                datetime(2024, 1, 1),
                datetime(2024, 12, 31)
            )
            
            workouts = result['workouts']
            assert len(workouts) == 1
        
        finally:
            Path(temp_path).unlink()
    
    def test_parse_empty_csv(self):
        """Test parsing empty CSV file."""
        parser = FitbodParser()
        
        csv_content = """Date,Exercise,Weight (kg),Reps,Duration (s),Warmup
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".csv", delete=False) as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            result = parser.parse(
                temp_path,
                datetime(2024, 1, 1),
                datetime(2024, 12, 31)
            )
            
            # Should return empty lists
            assert len(result['workouts']) == 0
        
        finally:
            Path(temp_path).unlink()
    
    def test_parse_nonexistent_file_raises_error(self):
        """Test that parsing nonexistent file raises ParseError."""
        parser = FitbodParser()
        
        with pytest.raises(ParseError) as exc_info:
            parser.parse(
                "/nonexistent/file.csv",
                datetime(2024, 1, 1),
                datetime(2024, 12, 31)
            )
        
        assert "not found" in str(exc_info.value).lower()
    
    def test_parse_invalid_date_range_raises_error(self):
        """Test that invalid date range raises ParseError."""
        parser = FitbodParser()
        
        csv_content = """Date,Exercise,Weight (kg),Reps,Duration (s),Warmup
2024-01-15T10:00:00,Barbell Squat,100,10,0,false
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".csv", delete=False) as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            with pytest.raises(ParseError) as exc_info:
                parser.parse(
                    temp_path,
                    datetime(2024, 12, 31),  # End before start
                    datetime(2024, 1, 1)
                )
            
            assert "invalid date range" in str(exc_info.value).lower()
        
        finally:
            Path(temp_path).unlink()
    
    def test_parse_cardio_workout_classification(self):
        """Test that cardio exercises are classified correctly."""
        parser = FitbodParser()
        
        csv_content = """Date,Exercise,Weight (kg),Reps,Duration (s),Warmup
2024-01-15T10:00:00,Treadmill,0,0,1800,false
2024-01-15T10:30:00,Jump Rope,0,100,300,false
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".csv", delete=False) as f:
            f.write(csv_content)
            temp_path = f.name
        
        try:
            result = parser.parse(
                temp_path,
                datetime(2024, 1, 1),
                datetime(2024, 12, 31)
            )
            
            workouts = result['workouts']
            assert len(workouts) == 1
            
            workout = workouts[0]
            # Should be classified as Cardio
            assert workout.workout_type == 'Cardio'
        
        finally:
            Path(temp_path).unlink()
