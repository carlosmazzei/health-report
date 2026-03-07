"""Unit tests for Apple Health parser."""

import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

import pytest

from health_report.parsers.apple_health import AppleHealthParser
from health_report.parsers.base import ParsedRecord, ParsedSleepRecord, ParsedWorkout
from health_report.utils.errors import ParseError


class TestAppleHealthParser:
    """Test suite for AppleHealthParser."""
    
    def test_parser_initialization(self):
        """Test that parser can be initialized."""
        parser = AppleHealthParser()
        assert parser is not None
        assert parser._element_count == 0
    
    def test_supported_metrics(self):
        """Test that parser returns list of supported metrics."""
        parser = AppleHealthParser()
        metrics = parser.supported_metrics
        
        assert isinstance(metrics, list)
        assert len(metrics) > 0
        assert 'rhr' in metrics
        assert 'hrv' in metrics
        assert 'weight_kg' in metrics
        assert 'steps' in metrics
    
    def test_validate_nonexistent_file(self):
        """Test validation fails for nonexistent file."""
        parser = AppleHealthParser()
        is_valid, error = parser.validate("/nonexistent/file.xml")
        
        assert is_valid is False
        assert "not found" in error.lower()
    
    def test_validate_invalid_extension(self):
        """Test validation fails for invalid file extension."""
        parser = AppleHealthParser()
        
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            temp_path = f.name
        
        try:
            is_valid, error = parser.validate(temp_path)
            assert is_valid is False
            assert "invalid file type" in error.lower()
        finally:
            Path(temp_path).unlink()
    
    def test_validate_valid_xml_structure(self):
        """Test validation succeeds for valid XML structure."""
        parser = AppleHealthParser()
        
        # Create a minimal valid Apple Health XML
        xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE HealthData>
<HealthData locale="en_US">
  <ExportDate value="2024-01-01 12:00:00 -0500"/>
  <Me HKCharacteristicTypeIdentifierDateOfBirth="1990-01-01"
      HKCharacteristicTypeIdentifierBiologicalSex="HKBiologicalSexMale"
      HKCharacteristicTypeIdentifierBloodType="HKBloodTypeNotSet"
      HKCharacteristicTypeIdentifierFitzpatrickSkinType="HKFitzpatrickSkinTypeNotSet"
      HKCharacteristicTypeIdentifierCardioFitnessMedicationsUse="HKCardioFitnessMedicationsUseNotSet"/>
  <Record type="HKQuantityTypeIdentifierStepCount" sourceName="iPhone" unit="count"
          creationDate="2024-01-01 10:00:00 -0500"
          startDate="2024-01-01 10:00:00 -0500"
          endDate="2024-01-01 10:01:00 -0500"
          value="100"/>
</HealthData>
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".xml", delete=False) as f:
            f.write(xml_content)
            temp_path = f.name
        
        try:
            is_valid, error = parser.validate(temp_path)
            assert is_valid is True
            assert error is None
        finally:
            Path(temp_path).unlink()
    
    def test_parse_quantity_record(self):
        """Test parsing a simple quantity record."""
        parser = AppleHealthParser()
        
        xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE HealthData>
<HealthData locale="en_US">
  <ExportDate value="2024-01-01 12:00:00 -0500"/>
  <Me HKCharacteristicTypeIdentifierDateOfBirth="1990-01-01"
      HKCharacteristicTypeIdentifierBiologicalSex="HKBiologicalSexMale"
      HKCharacteristicTypeIdentifierBloodType="HKBloodTypeNotSet"
      HKCharacteristicTypeIdentifierFitzpatrickSkinType="HKFitzpatrickSkinTypeNotSet"
      HKCharacteristicTypeIdentifierCardioFitnessMedicationsUse="HKCardioFitnessMedicationsUseNotSet"/>
  <Record type="HKQuantityTypeIdentifierStepCount" sourceName="iPhone" unit="count"
          creationDate="2024-01-15 10:00:00 -0500"
          startDate="2024-01-15 10:00:00 -0500"
          endDate="2024-01-15 10:01:00 -0500"
          value="100"/>
  <Record type="HKQuantityTypeIdentifierRestingHeartRate" sourceName="Apple Watch" unit="count/min"
          creationDate="2024-01-15 08:00:00 -0500"
          startDate="2024-01-15 08:00:00 -0500"
          endDate="2024-01-15 08:00:00 -0500"
          value="60"/>
</HealthData>
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".xml", delete=False) as f:
            f.write(xml_content)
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
            
            records = result['records']
            assert len(records) == 2
            
            # Check step count record
            step_record = next(r for r in records if r.metric_name == 'steps')
            assert step_record.value == 100
            assert step_record.unit == 'count'
            assert step_record.timestamp.year == 2024
            assert step_record.timestamp.month == 1
            assert step_record.timestamp.day == 15
            
            # Check RHR record
            rhr_record = next(r for r in records if r.metric_name == 'rhr')
            assert rhr_record.value == 60
            assert rhr_record.unit == 'bpm'
        
        finally:
            Path(temp_path).unlink()
    
    def test_parse_sleep_record(self):
        """Test parsing sleep analysis records."""
        parser = AppleHealthParser()
        
        xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE HealthData>
<HealthData locale="en_US">
  <ExportDate value="2024-01-01 12:00:00 -0500"/>
  <Me HKCharacteristicTypeIdentifierDateOfBirth="1990-01-01"
      HKCharacteristicTypeIdentifierBiologicalSex="HKBiologicalSexMale"
      HKCharacteristicTypeIdentifierBloodType="HKBloodTypeNotSet"
      HKCharacteristicTypeIdentifierFitzpatrickSkinType="HKFitzpatrickSkinTypeNotSet"
      HKCharacteristicTypeIdentifierCardioFitnessMedicationsUse="HKCardioFitnessMedicationsUseNotSet"/>
  <Record type="HKCategoryTypeIdentifierSleepAnalysis" sourceName="Apple Watch"
          creationDate="2024-01-15 07:00:00 -0500"
          startDate="2024-01-15 01:00:00 -0500"
          endDate="2024-01-15 02:30:00 -0500"
          value="HKCategoryValueSleepAnalysisAsleepDeep"/>
  <Record type="HKCategoryTypeIdentifierSleepAnalysis" sourceName="Apple Watch"
          creationDate="2024-01-15 07:00:00 -0500"
          startDate="2024-01-15 02:30:00 -0500"
          endDate="2024-01-15 04:00:00 -0500"
          value="HKCategoryValueSleepAnalysisAsleepREM"/>
</HealthData>
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".xml", delete=False) as f:
            f.write(xml_content)
            temp_path = f.name
        
        try:
            result = parser.parse(
                temp_path,
                datetime(2024, 1, 1),
                datetime(2024, 12, 31)
            )
            
            sleep_records = result['sleep']
            assert len(sleep_records) == 2
            
            # Check deep sleep record
            deep_record = sleep_records[0]
            assert deep_record.stage == 'deep'
            assert deep_record.duration_min == 90.0
            
            # Check REM sleep record
            rem_record = sleep_records[1]
            assert rem_record.stage == 'rem'
            assert rem_record.duration_min == 90.0
        
        finally:
            Path(temp_path).unlink()
    
    def test_parse_workout(self):
        """Test parsing workout records."""
        parser = AppleHealthParser()
        
        xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE HealthData>
<HealthData locale="en_US">
  <ExportDate value="2024-01-01 12:00:00 -0500"/>
  <Me HKCharacteristicTypeIdentifierDateOfBirth="1990-01-01"
      HKCharacteristicTypeIdentifierBiologicalSex="HKBiologicalSexMale"
      HKCharacteristicTypeIdentifierBloodType="HKBloodTypeNotSet"
      HKCharacteristicTypeIdentifierFitzpatrickSkinType="HKFitzpatrickSkinTypeNotSet"
      HKCharacteristicTypeIdentifierCardioFitnessMedicationsUse="HKCardioFitnessMedicationsUseNotSet"/>
  <Workout workoutActivityType="HKWorkoutActivityTypeRunning"
           duration="30" durationUnit="min"
           totalDistance="5" totalDistanceUnit="km"
           totalEnergyBurned="300" totalEnergyBurnedUnit="kcal"
           sourceName="Apple Watch"
           creationDate="2024-01-15 10:00:00 -0500"
           startDate="2024-01-15 10:00:00 -0500"
           endDate="2024-01-15 10:30:00 -0500">
    <WorkoutStatistics type="HKQuantityTypeIdentifierHeartRate"
                       startDate="2024-01-15 10:00:00 -0500"
                       endDate="2024-01-15 10:30:00 -0500"
                       average="150" maximum="170" unit="count/min"/>
  </Workout>
</HealthData>
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".xml", delete=False) as f:
            f.write(xml_content)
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
            assert workout.workout_type == 'Running'
            assert workout.duration_min == 30
            assert workout.calories == 300
            assert workout.distance_km == 5
            assert workout.stats['hr_avg'] == 150
            assert workout.stats['hr_max'] == 170
        
        finally:
            Path(temp_path).unlink()
    
    def test_parse_date_range_filtering(self):
        """Test that date range filtering works correctly."""
        parser = AppleHealthParser()
        
        xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE HealthData>
<HealthData locale="en_US">
  <ExportDate value="2024-01-01 12:00:00 -0500"/>
  <Me HKCharacteristicTypeIdentifierDateOfBirth="1990-01-01"
      HKCharacteristicTypeIdentifierBiologicalSex="HKBiologicalSexMale"
      HKCharacteristicTypeIdentifierBloodType="HKBloodTypeNotSet"
      HKCharacteristicTypeIdentifierFitzpatrickSkinType="HKFitzpatrickSkinTypeNotSet"
      HKCharacteristicTypeIdentifierCardioFitnessMedicationsUse="HKCardioFitnessMedicationsUseNotSet"/>
  <Record type="HKQuantityTypeIdentifierStepCount" sourceName="iPhone" unit="count"
          creationDate="2024-01-01 10:00:00 -0500"
          startDate="2024-01-01 10:00:00 -0500"
          endDate="2024-01-01 10:01:00 -0500"
          value="100"/>
  <Record type="HKQuantityTypeIdentifierStepCount" sourceName="iPhone" unit="count"
          creationDate="2024-06-15 10:00:00 -0500"
          startDate="2024-06-15 10:00:00 -0500"
          endDate="2024-06-15 10:01:00 -0500"
          value="200"/>
  <Record type="HKQuantityTypeIdentifierStepCount" sourceName="iPhone" unit="count"
          creationDate="2024-12-31 10:00:00 -0500"
          startDate="2024-12-31 10:00:00 -0500"
          endDate="2024-12-31 10:01:00 -0500"
          value="300"/>
</HealthData>
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".xml", delete=False) as f:
            f.write(xml_content)
            temp_path = f.name
        
        try:
            # Parse only June data
            result = parser.parse(
                temp_path,
                datetime(2024, 6, 1),
                datetime(2024, 6, 30)
            )
            
            records = result['records']
            assert len(records) == 1
            assert records[0].value == 200
        
        finally:
            Path(temp_path).unlink()
    
    def test_parse_unit_normalization(self):
        """Test that units are normalized correctly."""
        parser = AppleHealthParser()
        
        xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE HealthData>
<HealthData locale="en_US">
  <ExportDate value="2024-01-01 12:00:00 -0500"/>
  <Me HKCharacteristicTypeIdentifierDateOfBirth="1990-01-01"
      HKCharacteristicTypeIdentifierBiologicalSex="HKBiologicalSexMale"
      HKCharacteristicTypeIdentifierBloodType="HKBloodTypeNotSet"
      HKCharacteristicTypeIdentifierFitzpatrickSkinType="HKFitzpatrickSkinTypeNotSet"
      HKCharacteristicTypeIdentifierCardioFitnessMedicationsUse="HKCardioFitnessMedicationsUseNotSet"/>
  <Record type="HKQuantityTypeIdentifierBodyMass" sourceName="Withings" unit="lb"
          creationDate="2024-01-15 10:00:00 -0500"
          startDate="2024-01-15 10:00:00 -0500"
          endDate="2024-01-15 10:00:00 -0500"
          value="150"/>
  <Record type="HKQuantityTypeIdentifierBodyFatPercentage" sourceName="Withings" unit="percent"
          creationDate="2024-01-15 10:00:00 -0500"
          startDate="2024-01-15 10:00:00 -0500"
          endDate="2024-01-15 10:00:00 -0500"
          value="20"/>
</HealthData>
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".xml", delete=False) as f:
            f.write(xml_content)
            temp_path = f.name
        
        try:
            result = parser.parse(
                temp_path,
                datetime(2024, 1, 1),
                datetime(2024, 12, 31)
            )
            
            records = result['records']
            
            # Check weight conversion (150 lb ≈ 68.04 kg)
            weight_record = next(r for r in records if r.metric_name == 'weight_kg')
            assert 67 < weight_record.value < 69
            assert weight_record.unit == 'kg'
            
            # Check body fat percentage conversion (20% -> 0.20)
            bf_record = next(r for r in records if r.metric_name == 'body_fat_pct')
            assert 0.19 < bf_record.value < 0.21
            assert bf_record.unit == 'percent'
        
        finally:
            Path(temp_path).unlink()
    
    def test_parse_nonexistent_file_raises_error(self):
        """Test that parsing nonexistent file raises ParseError."""
        parser = AppleHealthParser()
        
        with pytest.raises(ParseError) as exc_info:
            parser.parse(
                "/nonexistent/file.xml",
                datetime(2024, 1, 1),
                datetime(2024, 12, 31)
            )
        
        assert "not found" in str(exc_info.value).lower()
    
    def test_parse_invalid_date_range_raises_error(self):
        """Test that invalid date range raises ParseError."""
        parser = AppleHealthParser()
        
        xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE HealthData>
<HealthData locale="en_US">
  <ExportDate value="2024-01-01 12:00:00 -0500"/>
</HealthData>
"""
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=".xml", delete=False) as f:
            f.write(xml_content)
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


class TestAppleHealthParserZipSupport:
    """Test ZIP archive support."""
    
    def test_validate_zip_with_export_xml(self):
        """Test validation succeeds for ZIP with export.xml."""
        parser = AppleHealthParser()
        
        xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE HealthData>
<HealthData locale="en_US">
  <ExportDate value="2024-01-01 12:00:00 -0500"/>
</HealthData>
"""
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a ZIP with export.xml
            zip_path = Path(tmpdir) / "export.zip"
            with zipfile.ZipFile(zip_path, 'w') as zf:
                zf.writestr("apple_health_export/export.xml", xml_content)
            
            is_valid, error = parser.validate(str(zip_path))
            assert is_valid is True
            assert error is None
    
    def test_validate_zip_without_export_xml(self):
        """Test validation fails for ZIP without export.xml."""
        parser = AppleHealthParser()
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a ZIP without export.xml
            zip_path = Path(tmpdir) / "export.zip"
            with zipfile.ZipFile(zip_path, 'w') as zf:
                zf.writestr("some_other_file.txt", "content")
            
            is_valid, error = parser.validate(str(zip_path))
            assert is_valid is False
            assert "no export xml" in error.lower()
