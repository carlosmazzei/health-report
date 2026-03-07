"""Integration tests for Running Form section with registry."""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from health_report.processing.schema import DailyMetrics
from health_report.reporting.generator import SectionRegistry
from health_report.reporting.sections.running import RunningFormSection
from health_report.visualization.engine import VisualizationEngine


@pytest.fixture
def sample_daily_metrics():
    """Create sample daily metrics with running form data."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    
    data = pd.DataFrame({
        "run_power_w": [250 + (i % 10) * 20 if i % 3 != 0 else float('nan') for i in range(len(dates))],
        "run_cadence_spm": [175 + (i % 5) * 2 if i % 3 != 0 else float('nan') for i in range(len(dates))],
        "run_stride_m": [1.2 + (i % 8) * 0.05 if i % 3 != 0 else float('nan') for i in range(len(dates))],
        "run_vert_osc_cm": [8.0 + (i % 6) * 0.5 if i % 3 != 0 else float('nan') for i in range(len(dates))],
        "run_gct_ms": [240 + (i % 7) * 10 if i % 3 != 0 else float('nan') for i in range(len(dates))],
    }, index=dates)
    
    return DailyMetrics(data=data)


@pytest.fixture
def viz_engine():
    """Create visualization engine."""
    return VisualizationEngine()


def test_running_section_registration():
    """Test that running section can be registered."""
    registry = SectionRegistry()
    section = RunningFormSection()
    
    registry.register(section)
    
    retrieved = registry.get("running_form")
    assert retrieved is not None
    assert retrieved.metadata.name == "running_form"


def test_running_section_in_ordered_list():
    """Test that running section appears in correct order."""
    registry = SectionRegistry()
    
    # Register multiple sections
    from health_report.reporting.sections.recovery import RecoveryDashboardSection
    from health_report.reporting.sections.sleep import SleepAnalysisSection
    from health_report.reporting.sections.training import TrainingLoadSection
    from health_report.reporting.sections.body_comp import BodyCompositionSection
    from health_report.reporting.sections.strength import StrengthProgressionSection
    from health_report.reporting.sections.correlations import CorrelationsSection
    
    registry.register(RecoveryDashboardSection())
    registry.register(SleepAnalysisSection())
    registry.register(TrainingLoadSection())
    registry.register(BodyCompositionSection())
    registry.register(StrengthProgressionSection())
    registry.register(CorrelationsSection())
    registry.register(RunningFormSection())
    
    sections = registry.list_sections()
    
    # Find running section in the list
    running_section = next(s for s in sections if s.metadata.name == "running_form")
    assert running_section.metadata.order == 7
    
    # Verify it's in the correct position (after correlations, before wellness)
    section_names = [s.metadata.name for s in sections]
    running_index = section_names.index("running_form")
    correlations_index = section_names.index("correlations")
    
    assert running_index > correlations_index


def test_running_section_end_to_end(sample_daily_metrics, viz_engine):
    """Test complete workflow: register, check, and generate."""
    registry = SectionRegistry()
    section = RunningFormSection()
    registry.register(section)
    
    # Retrieve from registry
    retrieved = registry.get("running_form")
    
    # Check if can generate
    assert retrieved.can_generate(sample_daily_metrics) is True
    
    # Generate section
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        result = retrieved.generate(sample_daily_metrics, viz_engine, output_dir)
        
        assert result is not None
        assert result.exists()
        assert result.name == "running_form.png"


def test_running_section_skipped_when_data_missing(viz_engine):
    """Test that running section is skipped when required data is missing."""
    registry = SectionRegistry()
    section = RunningFormSection()
    registry.register(section)
    
    # Create metrics without running form data
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame({
        "rhr": [60 for _ in range(len(dates))],
        "hrv": [50 for _ in range(len(dates))],
    }, index=dates)
    metrics = DailyMetrics(data=data)
    
    # Check that section cannot be generated
    retrieved = registry.get("running_form")
    assert retrieved.can_generate(metrics) is False


def test_multiple_sections_ordering():
    """Test that running section orders correctly with other sections."""
    registry = SectionRegistry()
    
    from health_report.reporting.sections.recovery import RecoveryDashboardSection
    from health_report.reporting.sections.sleep import SleepAnalysisSection
    from health_report.reporting.sections.training import TrainingLoadSection
    from health_report.reporting.sections.body_comp import BodyCompositionSection
    from health_report.reporting.sections.strength import StrengthProgressionSection
    from health_report.reporting.sections.correlations import CorrelationsSection
    
    # Register sections in random order
    registry.register(RunningFormSection())
    registry.register(TrainingLoadSection())
    registry.register(RecoveryDashboardSection())
    registry.register(StrengthProgressionSection())
    registry.register(SleepAnalysisSection())
    registry.register(BodyCompositionSection())
    registry.register(CorrelationsSection())
    
    sections = registry.list_sections()
    
    # Verify sections are ordered correctly
    expected_order = [
        "recovery_dashboard",  # order 1
        "sleep_analysis",      # order 2
        "training_load",       # order 3
        "body_composition",    # order 4
        "strength_progression", # order 5
        "correlations",        # order 6
        "running_form",        # order 7
    ]
    
    actual_order = [s.metadata.name for s in sections]
    assert actual_order == expected_order


def test_running_section_with_complete_workflow(sample_daily_metrics):
    """Test complete workflow: register multiple sections and generate running form."""
    from health_report.reporting.sections.recovery import RecoveryDashboardSection
    from health_report.reporting.sections.sleep import SleepAnalysisSection
    
    registry = SectionRegistry()
    
    # Register multiple sections
    registry.register(RecoveryDashboardSection())
    registry.register(SleepAnalysisSection())
    registry.register(RunningFormSection())
    
    viz_engine = VisualizationEngine()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        
        # Generate all sections that can be generated
        generated_sections = []
        for section in registry.list_sections():
            if section.can_generate(sample_daily_metrics):
                result = section.generate(sample_daily_metrics, viz_engine, output_dir)
                if result:
                    generated_sections.append(section.metadata.name)
        
        # Running form should be generated
        assert "running_form" in generated_sections
        
        # Verify the file exists
        running_form_path = output_dir / "running_form.png"
        assert running_form_path.exists()


def test_running_section_metadata_consistency():
    """Test that running section metadata is consistent with other sections."""
    section = RunningFormSection()
    metadata = section.metadata
    
    # Verify metadata structure
    assert isinstance(metadata.name, str)
    assert isinstance(metadata.title, str)
    assert isinstance(metadata.order, int)
    assert isinstance(metadata.required_metrics, list)
    assert isinstance(metadata.optional_metrics, list)
    
    # Verify all required metrics are strings
    assert all(isinstance(m, str) for m in metadata.required_metrics)
    assert all(isinstance(m, str) for m in metadata.optional_metrics)
    
    # Verify no overlap between required and optional
    required_set = set(metadata.required_metrics)
    optional_set = set(metadata.optional_metrics)
    assert len(required_set & optional_set) == 0
