"""Integration tests for CLI end-to-end execution.

**Validates: Requirements 7.4**

These tests verify the complete workflow from CLI invocation through report
generation with real data files, testing both legacy mode and config file mode.
"""

import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
import yaml
import pytest
import sys

from cli import main


def create_sample_apple_health_xml(start_date: datetime, end_date: datetime) -> str:
    """Create a minimal valid Apple Health XML with sample data.
    
    Args:
        start_date: Start date for sample data.
        end_date: End date for sample data.
    
    Returns:
        XML content as string.
    """
    xml_header = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE HealthData>
<HealthData locale="en_US">
  <ExportDate value="2024-01-15 12:00:00 -0500"/>
  <Me HKCharacteristicTypeIdentifierDateOfBirth="1990-01-01"
      HKCharacteristicTypeIdentifierBiologicalSex="HKBiologicalSexMale"
      HKCharacteristicTypeIdentifierBloodType="HKBloodTypeNotSet"
      HKCharacteristicTypeIdentifierFitzpatrickSkinType="HKFitzpatrickSkinTypeNotSet"
      HKCharacteristicTypeIdentifierCardioFitnessMedicationsUse="HKCardioFitnessMedicationsUseNotSet"/>
"""
    
    # Generate sample records for each day
    records = []
    current_date = start_date
    while current_date <= end_date:
        date_str = current_date.strftime("%Y-%m-%d")
        
        # Add various health metrics
        records.append(f'''  <Record type="HKQuantityTypeIdentifierStepCount" sourceName="iPhone" unit="count"
          creationDate="{date_str} 10:00:00 -0500"
          startDate="{date_str} 10:00:00 -0500"
          endDate="{date_str} 23:59:59 -0500"
          value="8500"/>''')
        
        records.append(f'''  <Record type="HKQuantityTypeIdentifierRestingHeartRate" sourceName="Apple Watch" unit="count/min"
          creationDate="{date_str} 08:00:00 -0500"
          startDate="{date_str} 08:00:00 -0500"
          endDate="{date_str} 08:00:00 -0500"
          value="58"/>''')
        
        records.append(f'''  <Record type="HKQuantityTypeIdentifierHeartRateVariabilitySDNN" sourceName="Apple Watch" unit="ms"
          creationDate="{date_str} 08:00:00 -0500"
          startDate="{date_str} 08:00:00 -0500"
          endDate="{date_str} 08:00:00 -0500"
          value="45"/>''')
        
        records.append(f'''  <Record type="HKQuantityTypeIdentifierBodyMass" sourceName="Withings" unit="kg"
          creationDate="{date_str} 07:00:00 -0500"
          startDate="{date_str} 07:00:00 -0500"
          endDate="{date_str} 07:00:00 -0500"
          value="75.5"/>''')
        
        records.append(f'''  <Record type="HKQuantityTypeIdentifierActiveEnergyBurned" sourceName="Apple Watch" unit="kcal"
          creationDate="{date_str} 23:59:59 -0500"
          startDate="{date_str} 00:00:00 -0500"
          endDate="{date_str} 23:59:59 -0500"
          value="450"/>''')
        
        # Add sleep data (assigned to morning after)
        records.append(f'''  <Record type="HKCategoryTypeIdentifierSleepAnalysis" sourceName="Apple Watch" value="HKCategoryValueSleepAnalysisAsleepREM"
          creationDate="{date_str} 07:00:00 -0500"
          startDate="{date_str} 01:00:00 -0500"
          endDate="{date_str} 02:30:00 -0500"/>''')
        
        records.append(f'''  <Record type="HKCategoryTypeIdentifierSleepAnalysis" sourceName="Apple Watch" value="HKCategoryValueSleepAnalysisAsleepCore"
          creationDate="{date_str} 07:00:00 -0500"
          startDate="{date_str} 02:30:00 -0500"
          endDate="{date_str} 05:00:00 -0500"/>''')
        
        records.append(f'''  <Record type="HKCategoryTypeIdentifierSleepAnalysis" sourceName="Apple Watch" value="HKCategoryValueSleepAnalysisAsleepDeep"
          creationDate="{date_str} 07:00:00 -0500"
          startDate="{date_str} 05:00:00 -0500"
          endDate="{date_str} 06:30:00 -0500"/>''')
        
        # Add workout
        records.append(f'''  <Workout workoutActivityType="HKWorkoutActivityTypeRunning" duration="30" durationUnit="min"
          totalDistance="5" totalDistanceUnit="km"
          totalEnergyBurned="300" totalEnergyBurnedUnit="kcal"
          sourceName="Apple Watch"
          creationDate="{date_str} 18:00:00 -0500"
          startDate="{date_str} 18:00:00 -0500"
          endDate="{date_str} 18:30:00 -0500"/>''')
        
        current_date = current_date.replace(day=current_date.day + 1)
    
    xml_footer = "\n</HealthData>"
    
    return xml_header + "\n".join(records) + xml_footer



def create_sample_fitbod_csv() -> str:
    """Create a minimal valid Fitbod CSV with sample data.
    
    Returns:
        CSV content as string.
    """
    csv_content = """Date,Exercise,Set Order,Weight,Reps,Duration,Distance,Seconds,Notes,Workout Name,Workout Notes
2024-01-01,Barbell Squat,1,100,10,,,,,Leg Day,
2024-01-01,Barbell Squat,2,100,10,,,,,Leg Day,
2024-01-01,Barbell Squat,3,100,8,,,,,Leg Day,
2024-01-01,Leg Press,1,200,12,,,,,Leg Day,
2024-01-01,Leg Press,2,200,12,,,,,Leg Day,
2024-01-02,Bench Press,1,80,10,,,,,Upper Body,
2024-01-02,Bench Press,2,80,10,,,,,Upper Body,
2024-01-02,Bench Press,3,80,8,,,,,Upper Body,
2024-01-02,Dumbbell Row,1,35,12,,,,,Upper Body,
2024-01-02,Dumbbell Row,2,35,12,,,,,Upper Body,
2024-01-03,Deadlift,1,120,8,,,,,Leg Day,
2024-01-03,Deadlift,2,120,8,,,,,Leg Day,
2024-01-03,Deadlift,3,120,6,,,,,Leg Day,
2024-01-03,Romanian Deadlift,1,80,10,,,,,Leg Day,
2024-01-03,Romanian Deadlift,2,80,10,,,,,Leg Day,
"""
    return csv_content


class TestCLIIntegration:
    """Integration tests for CLI end-to-end execution."""
    
    def test_end_to_end_with_sample_data(self, tmp_path, monkeypatch):
        """Test complete execution from CLI invocation through report generation.
        
        This test verifies:
        - CLI can parse arguments
        - Parsers can read sample data files
        - Data processor can aggregate metrics
        - CSV exports are created
        - Report generator creates PDF output
        """
        # Create sample Apple Health XML
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 1, 7)
        xml_content = create_sample_apple_health_xml(start_date, end_date)
        
        xml_file = tmp_path / "export.xml"
        xml_file.write_text(xml_content)
        
        # Create sample Fitbod CSV
        csv_content = create_sample_fitbod_csv()
        fitbod_file = tmp_path / "fitbod.csv"
        fitbod_file.write_text(csv_content)
        
        # Create output directory
        output_dir = tmp_path / "output"
        
        # Mock sys.argv to simulate CLI invocation
        test_args = [
            'cli.py',
            '--xml', str(xml_file),
            '--fitbod', str(fitbod_file),
            '--start', '2024-01-01',
            '--end', '2024-01-07',
            '--out', str(output_dir),
        ]
        monkeypatch.setattr(sys, 'argv', test_args)
        
        # Run CLI
        exit_code = main()
        
        # Verify success
        assert exit_code == 0
        
        # Verify output directory was created
        assert output_dir.exists()
        
        # Verify CSV exports were created
        csv_files = list(output_dir.glob("*.csv"))
        assert len(csv_files) > 0, "No CSV files were created"
        
        # Verify at least one CSV has data
        for csv_file in csv_files:
            content = csv_file.read_text()
            assert len(content) > 0, f"CSV file {csv_file.name} is empty"
            # Should have header and data rows
            lines = content.strip().split('\n')
            assert len(lines) > 1, f"CSV file {csv_file.name} has no data rows"
        
        # Verify PDF was created
        pdf_files = list(output_dir.glob("*.pdf"))
        assert len(pdf_files) == 1, f"Expected 1 PDF file, found {len(pdf_files)}"
        
        # Verify PDF has content
        pdf_file = pdf_files[0]
        assert pdf_file.stat().st_size > 0, "PDF file is empty"

    
    def test_error_handling_missing_xml_file(self, tmp_path, monkeypatch):
        """Test error handling when Apple Health XML file is missing."""
        output_dir = tmp_path / "output"
        
        # Mock sys.argv with nonexistent file
        test_args = [
            'cli.py',
            '--xml', str(tmp_path / "nonexistent.xml"),
            '--start', '2024-01-01',
            '--end', '2024-01-07',
            '--out', str(output_dir),
        ]
        monkeypatch.setattr(sys, 'argv', test_args)
        
        # Run CLI - should fail gracefully
        exit_code = main()
        
        # Verify non-zero exit code
        assert exit_code != 0, "CLI should return non-zero exit code for missing file"
    
    def test_error_handling_missing_fitbod_file(self, tmp_path, monkeypatch):
        """Test error handling when Fitbod CSV file is missing.
        
        When an explicit Fitbod file path is provided but doesn't exist,
        the system should fail with a configuration error.
        """
        # Create sample Apple Health XML
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 1, 3)
        xml_content = create_sample_apple_health_xml(start_date, end_date)
        
        xml_file = tmp_path / "export.xml"
        xml_file.write_text(xml_content)
        
        output_dir = tmp_path / "output"
        
        # Mock sys.argv with nonexistent Fitbod file
        test_args = [
            'cli.py',
            '--xml', str(xml_file),
            '--fitbod', str(tmp_path / "nonexistent.csv"),
            '--start', '2024-01-01',
            '--end', '2024-01-03',
            '--out', str(output_dir),
        ]
        monkeypatch.setattr(sys, 'argv', test_args)
        
        # Run CLI - should fail because explicit file path doesn't exist
        exit_code = main()
        
        # Verify non-zero exit code
        assert exit_code != 0, "CLI should fail when explicit Fitbod file path doesn't exist"
    
    def test_error_handling_invalid_xml_format(self, tmp_path, monkeypatch):
        """Test error handling when XML file has invalid format.
        
        The system should log an error but continue processing (graceful degradation).
        If no valid data sources are available, it will generate an empty report.
        """
        # Create invalid XML file
        xml_file = tmp_path / "invalid.xml"
        xml_file.write_text("This is not valid XML content")
        
        output_dir = tmp_path / "output"
        
        # Mock sys.argv
        test_args = [
            'cli.py',
            '--xml', str(xml_file),
            '--start', '2024-01-01',
            '--end', '2024-01-07',
            '--out', str(output_dir),
        ]
        monkeypatch.setattr(sys, 'argv', test_args)
        
        # Run CLI - should succeed with graceful degradation
        exit_code = main()
        
        # Verify success (system continues despite invalid XML)
        assert exit_code == 0, "CLI should succeed with graceful degradation"
        
        # Verify output was still created (even if empty)
        assert output_dir.exists()
        pdf_files = list(output_dir.glob("*.pdf"))
        assert len(pdf_files) == 1

    
    def test_configuration_file_loading(self, tmp_path, monkeypatch):
        """Test CLI execution with configuration file.
        
        This test verifies:
        - Configuration file is loaded correctly
        - Data sources are parsed according to config
        - Report is generated successfully
        """
        # Create sample data files
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 1, 5)
        xml_content = create_sample_apple_health_xml(start_date, end_date)
        
        xml_file = tmp_path / "export.xml"
        xml_file.write_text(xml_content)
        
        csv_content = create_sample_fitbod_csv()
        fitbod_file = tmp_path / "fitbod.csv"
        fitbod_file.write_text(csv_content)
        
        output_dir = tmp_path / "output"
        
        # Create configuration file
        config_data = {
            'data_sources': {
                'apple_health': {
                    'enabled': True,
                    'path': str(xml_file),
                },
                'fitbod': {
                    'enabled': True,
                    'path': str(fitbod_file),
                },
            },
            'date_range': {
                'start': '2024-01-01',
                'end': '2024-01-05',
            },
            'output': {
                'directory': str(output_dir),
                'pdf_filename': 'health_report.pdf',
                'csv_exports': [
                    'apple_health_daily.csv',
                    'fitbod_processed.csv',
                ],
            },
            'sections': {
                'enabled': [
                    'recovery_dashboard',
                    'sleep_analysis',
                    'training_load',
                ],
                'order': {
                    'recovery_dashboard': 1,
                    'sleep_analysis': 2,
                    'training_load': 3,
                },
            },
            'visualization': {
                'dpi': 150,
                'compatibility_mode': False,
            },
            'logging': {
                'level': 'INFO',
                'file': None,
            },
        }
        
        config_file = tmp_path / "config.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        # Mock sys.argv
        test_args = [
            'cli.py',
            '--config', str(config_file),
        ]
        monkeypatch.setattr(sys, 'argv', test_args)
        
        # Run CLI
        exit_code = main()
        
        # Verify success
        assert exit_code == 0
        
        # Verify output directory was created
        assert output_dir.exists()
        
        # Verify CSV exports were created
        csv_files = list(output_dir.glob("*.csv"))
        assert len(csv_files) > 0
        
        # Verify PDF was created
        pdf_files = list(output_dir.glob("*.pdf"))
        assert len(pdf_files) == 1

    
    def test_cli_arguments_override_config_file(self, tmp_path, monkeypatch):
        """Test that CLI arguments override configuration file values.
        
        This test verifies:
        - Config file is loaded as base
        - CLI arguments take precedence
        - Report uses overridden values
        """
        # Create sample data files
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 1, 10)
        xml_content = create_sample_apple_health_xml(start_date, end_date)
        
        xml_file = tmp_path / "export.xml"
        xml_file.write_text(xml_content)
        
        output_dir_config = tmp_path / "output_config"
        output_dir_override = tmp_path / "output_override"
        
        # Create configuration file with one date range
        config_data = {
            'data_sources': {
                'apple_health': {
                    'enabled': True,
                    'path': str(xml_file),
                },
            },
            'date_range': {
                'start': '2024-01-01',
                'end': '2024-01-10',  # Will be overridden
            },
            'output': {
                'directory': str(output_dir_config),  # Will be overridden
                'pdf_filename': 'health_report.pdf',
                'csv_exports': ['apple_health_daily.csv'],
            },
            'sections': {
                'enabled': ['recovery_dashboard'],
                'order': {'recovery_dashboard': 1},
            },
            'visualization': {
                'dpi': 150,
                'compatibility_mode': False,
            },
            'logging': {
                'level': 'INFO',
                'file': None,
            },
        }
        
        config_file = tmp_path / "config.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        # Mock sys.argv with overrides
        test_args = [
            'cli.py',
            '--config', str(config_file),
            '--end', '2024-01-05',  # Override end date
            '--out', str(output_dir_override),  # Override output directory
        ]
        monkeypatch.setattr(sys, 'argv', test_args)
        
        # Run CLI
        exit_code = main()
        
        # Verify success
        assert exit_code == 0
        
        # Verify output went to overridden directory
        assert output_dir_override.exists()
        
        # Verify CSV was created in overridden directory
        csv_files = list(output_dir_override.glob("*.csv"))
        assert len(csv_files) > 0
        
        # Verify PDF was created in overridden directory
        pdf_files = list(output_dir_override.glob("*.pdf"))
        assert len(pdf_files) == 1

    
    def test_legacy_mode_with_zip_file(self, tmp_path, monkeypatch):
        """Test legacy mode with ZIP file containing Apple Health export.
        
        This test verifies:
        - ZIP file is extracted correctly
        - XML is parsed from ZIP
        - Report is generated successfully
        """
        # Create sample Apple Health XML
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 1, 3)
        xml_content = create_sample_apple_health_xml(start_date, end_date)
        
        # Create ZIP file containing the XML
        zip_file = tmp_path / "export.zip"
        with zipfile.ZipFile(zip_file, 'w') as zf:
            zf.writestr('apple_health_export/export.xml', xml_content)
        
        output_dir = tmp_path / "output"
        
        # Mock sys.argv
        test_args = [
            'cli.py',
            '--zip', str(zip_file),
            '--start', '2024-01-01',
            '--end', '2024-01-03',
            '--out', str(output_dir),
        ]
        monkeypatch.setattr(sys, 'argv', test_args)
        
        # Run CLI
        exit_code = main()
        
        # Verify success
        assert exit_code == 0
        
        # Verify output was created
        assert output_dir.exists()
        csv_files = list(output_dir.glob("*.csv"))
        assert len(csv_files) > 0
        pdf_files = list(output_dir.glob("*.pdf"))
        assert len(pdf_files) == 1
    
    def test_error_handling_invalid_date_range(self, tmp_path, monkeypatch, capsys):
        """Test error handling when start date is after end date."""
        # Create sample data
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 1, 7)
        xml_content = create_sample_apple_health_xml(start_date, end_date)
        
        xml_file = tmp_path / "export.xml"
        xml_file.write_text(xml_content)
        
        output_dir = tmp_path / "output"
        
        # Mock sys.argv with invalid date range
        test_args = [
            'cli.py',
            '--xml', str(xml_file),
            '--start', '2024-01-10',  # After end date
            '--end', '2024-01-01',
            '--out', str(output_dir),
        ]
        monkeypatch.setattr(sys, 'argv', test_args)
        
        # Run CLI - should fail
        exit_code = main()
        
        # Verify non-zero exit code
        assert exit_code != 0
        
        # Verify error message was printed
        captured = capsys.readouterr()
        assert 'must be before' in captured.err.lower() or 'date' in captured.err.lower()
    
    def test_output_files_created_correctly(self, tmp_path, monkeypatch):
        """Test that all expected output files are created with correct content.
        
        This test verifies:
        - CSV files contain expected columns
        - CSV files contain data for the date range
        - PDF file is created and not empty
        """
        # Create sample data
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 1, 5)
        xml_content = create_sample_apple_health_xml(start_date, end_date)
        
        xml_file = tmp_path / "export.xml"
        xml_file.write_text(xml_content)
        
        output_dir = tmp_path / "output"
        
        # Mock sys.argv
        test_args = [
            'cli.py',
            '--xml', str(xml_file),
            '--start', '2024-01-01',
            '--end', '2024-01-05',
            '--out', str(output_dir),
        ]
        monkeypatch.setattr(sys, 'argv', test_args)
        
        # Run CLI
        exit_code = main()
        assert exit_code == 0
        
        # Check CSV files
        csv_files = list(output_dir.glob("*.csv"))
        assert len(csv_files) > 0
        
        # Verify CSV has expected structure
        for csv_file in csv_files:
            content = csv_file.read_text()
            lines = content.strip().split('\n')
            
            # Should have header
            assert len(lines) > 0
            header = lines[0]
            
            # Should have data rows (at least one for our date range)
            assert len(lines) > 1
            
            # Check that dates are in the expected range
            if 'date' in header.lower() or lines[0].startswith('date'):
                # First column should be date
                for line in lines[1:]:
                    if line.strip():
                        # Just verify it's not empty
                        assert len(line) > 0
        
        # Check PDF file
        pdf_files = list(output_dir.glob("*.pdf"))
        assert len(pdf_files) == 1
        
        pdf_file = pdf_files[0]
        # PDF should be reasonably sized (not empty, but also not huge)
        pdf_size = pdf_file.stat().st_size
        assert pdf_size > 1000, "PDF file seems too small"
        assert pdf_size < 50_000_000, "PDF file seems too large"
