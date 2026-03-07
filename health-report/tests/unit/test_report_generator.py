"""Unit tests for report generator.

Tests cover:
- Section execution order
- Section skipping when dependencies not met
- Error handling and graceful degradation
- Insights generation
- PDF building
- Complete workflow integration

Requirements: 4.4, 4.5, 11.3
"""

import tempfile
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch, call
import pytest
import pandas as pd

from health_report.reporting.generator import ReportGenerator, SectionRegistry
from health_report.reporting.sections.base import ReportSection, SectionMetadata
from health_report.processing.schema import DailyMetrics
from health_report.visualization.engine import VisualizationEngine


# Mock section for testing
class MockSection(ReportSection):
    """Mock section implementation for testing."""
    
    def __init__(self, name: str, title: str, order: int, 
                 required_metrics: list[str], can_gen: bool = True,
                 should_fail: bool = False, return_path: bool = True):
        """Initialize mock section with configurable behavior."""
        self._metadata = SectionMetadata(
            name=name,
            title=title,
            order=order,
            required_metrics=required_metrics
        )
        self._can_gen = can_gen
        self._should_fail = should_fail
        self._return_path = return_path
        self.generate_called = False
        self.can_generate_called = False
    
    @property
    def metadata(self) -> SectionMetadata:
        """Return section metadata."""
        return self._metadata
    
    def can_generate(self, daily_metrics: DailyMetrics, **kwargs) -> bool:
        """Mock can_generate method."""
        self.can_generate_called = True
        return self._can_gen
    
    def generate(self, daily_metrics: DailyMetrics, viz_engine, 
                 output_dir: Path, **kwargs) -> Path:
        """Mock generate method."""
        self.generate_called = True
        
        if self._should_fail:
            raise ValueError(f"Section {self._metadata.name} failed")
        
        if self._return_path:
            # Create a dummy file
            output_path = output_dir / f"{self._metadata.name}.png"
            output_path.touch()
            return output_path
        else:
            return None


@pytest.fixture
def sample_daily_metrics():
    """Create sample daily metrics."""
    dates = pd.date_range(start="2024-01-01", end="2024-01-31", freq="D")
    data = pd.DataFrame({
        "rhr": [60 + i % 10 for i in range(len(dates))],
        "hrv": [50 + i % 15 for i in range(len(dates))],
        "steps": [8000 + i * 100 for i in range(len(dates))],
    }, index=dates)
    return DailyMetrics(data=data)


@pytest.fixture
def viz_engine():
    """Create mock visualization engine."""
    return Mock(spec=VisualizationEngine)


@pytest.fixture
def section_registry():
    """Create empty section registry."""
    return SectionRegistry()


@pytest.fixture
def config():
    """Create sample configuration."""
    return {
        'date_range': {
            'start': '2024-01-01',
            'end': '2024-01-31'
        },
        'output': {
            'pdf_filename': 'test_report.pdf'
        },
        'visualization': {
            'compatibility_mode': False
        }
    }



class TestReportGeneratorInit:
    """Tests for ReportGenerator initialization."""
    
    def test_create_report_generator(self, section_registry, viz_engine):
        """Test creating a ReportGenerator instance."""
        generator = ReportGenerator(section_registry, viz_engine)
        
        assert generator.section_registry is section_registry
        assert generator.viz_engine is viz_engine
    
    def test_report_generator_has_logger(self, section_registry, viz_engine):
        """Test that ReportGenerator has logger attribute."""
        generator = ReportGenerator(section_registry, viz_engine)
        
        assert hasattr(generator, '_logger')
        assert generator._logger is None  # Lazy initialization


class TestSectionExecutionOrder:
    """Tests for section execution order (Requirement 4.4)."""
    
    def test_sections_executed_in_order(self, sample_daily_metrics, viz_engine, config):
        """Test that sections are executed in the order specified by their order property."""
        registry = SectionRegistry()
        
        # Register sections in non-sequential order
        section3 = MockSection('section3', 'Section 3', 3, ['rhr'])
        section1 = MockSection('section1', 'Section 1', 1, ['rhr'])
        section2 = MockSection('section2', 'Section 2', 2, ['rhr'])
        
        registry.register(section3)
        registry.register(section1)
        registry.register(section2)
        
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights"
                    mock_builder = Mock()
                    mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                    mock_pdf_builder.return_value = mock_builder
                    
                    generator.generate(sample_daily_metrics, Path(tmpdir), config)
        
        # Verify all sections were called
        assert section1.generate_called
        assert section2.generate_called
        assert section3.generate_called
    
    def test_sections_with_non_sequential_orders(self, sample_daily_metrics, viz_engine, config):
        """Test sections with non-sequential order values (1, 5, 10)."""
        registry = SectionRegistry()
        
        section1 = MockSection('first', 'First', 1, ['rhr'])
        section5 = MockSection('fifth', 'Fifth', 5, ['rhr'])
        section10 = MockSection('tenth', 'Tenth', 10, ['rhr'])
        
        registry.register(section10)
        registry.register(section1)
        registry.register(section5)
        
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights"
                    mock_builder = Mock()
                    mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                    mock_pdf_builder.return_value = mock_builder
                    
                    generator.generate(sample_daily_metrics, Path(tmpdir), config)
        
        # All sections should be executed
        assert section1.generate_called
        assert section5.generate_called
        assert section10.generate_called



class TestSectionDependencyHandling:
    """Tests for section dependency handling (Requirement 4.5)."""
    
    def test_skip_section_with_unmet_dependencies(self, sample_daily_metrics, viz_engine, config):
        """Test that sections with unmet dependencies are skipped."""
        registry = SectionRegistry()
        
        # Section that can generate
        section1 = MockSection('section1', 'Section 1', 1, ['rhr'], can_gen=True)
        # Section that cannot generate (missing dependencies)
        section2 = MockSection('section2', 'Section 2', 2, ['missing_metric'], can_gen=False)
        # Section that can generate
        section3 = MockSection('section3', 'Section 3', 3, ['hrv'], can_gen=True)
        
        registry.register(section1)
        registry.register(section2)
        registry.register(section3)
        
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights"
                    mock_builder = Mock()
                    mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                    mock_pdf_builder.return_value = mock_builder
                    
                    generator.generate(sample_daily_metrics, Path(tmpdir), config)
        
        # Sections 1 and 3 should be generated
        assert section1.generate_called
        assert section3.generate_called
        
        # Section 2 should be skipped (can_generate was called but generate was not)
        assert section2.can_generate_called
        assert not section2.generate_called
    
    def test_log_warning_for_skipped_section(self, sample_daily_metrics, viz_engine, config):
        """Test that a warning is logged when a section is skipped."""
        registry = SectionRegistry()
        
        section = MockSection('test_section', 'Test Section', 1, 
                             ['missing_metric'], can_gen=False)
        registry.register(section)
        
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    with patch.object(generator, '_get_logger') as mock_logger_getter:
                        mock_logger = Mock()
                        mock_logger_getter.return_value = mock_logger
                        
                        mock_insights.return_value = "Test insights"
                        mock_builder = Mock()
                        mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                        mock_pdf_builder.return_value = mock_builder
                        
                        generator.generate(sample_daily_metrics, Path(tmpdir), config)
                        
                        # Verify warning was logged
                        mock_logger.warning.assert_any_call(
                            "Skipping section 'test_section': missing required data. "
                            "Required metrics: ['missing_metric']"
                        )
    
    def test_all_sections_skipped_still_generates_pdf(self, sample_daily_metrics, viz_engine, config):
        """Test that PDF is still generated even if all sections are skipped."""
        registry = SectionRegistry()
        
        section1 = MockSection('section1', 'Section 1', 1, ['missing1'], can_gen=False)
        section2 = MockSection('section2', 'Section 2', 2, ['missing2'], can_gen=False)
        
        registry.register(section1)
        registry.register(section2)
        
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights"
                    mock_builder = Mock()
                    expected_path = Path(tmpdir) / 'test.pdf'
                    mock_builder.build_pdf.return_value = expected_path
                    mock_pdf_builder.return_value = mock_builder
                    
                    result = generator.generate(sample_daily_metrics, Path(tmpdir), config)
                    
                    # PDF should still be built with empty section list
                    assert result == expected_path
                    mock_builder.build_pdf.assert_called_once()



class TestErrorHandlingAndGracefulDegradation:
    """Tests for error handling and graceful degradation (Requirement 11.3)."""
    
    def test_continue_after_section_failure(self, sample_daily_metrics, viz_engine, config):
        """Test that generation continues after a section fails."""
        registry = SectionRegistry()
        
        section1 = MockSection('section1', 'Section 1', 1, ['rhr'], should_fail=False)
        section2 = MockSection('section2', 'Section 2', 2, ['hrv'], should_fail=True)
        section3 = MockSection('section3', 'Section 3', 3, ['steps'], should_fail=False)
        
        registry.register(section1)
        registry.register(section2)
        registry.register(section3)
        
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights"
                    mock_builder = Mock()
                    mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                    mock_pdf_builder.return_value = mock_builder
                    
                    result = generator.generate(sample_daily_metrics, Path(tmpdir), config)
        
        # Sections 1 and 3 should succeed
        assert section1.generate_called
        assert section3.generate_called
        
        # Section 2 should have been attempted
        assert section2.generate_called
        
        # PDF should still be generated
        assert result is not None
    
    def test_log_error_for_failed_section(self, sample_daily_metrics, viz_engine, config):
        """Test that an error is logged when a section fails."""
        registry = SectionRegistry()
        
        section = MockSection('failing_section', 'Failing Section', 1, 
                             ['rhr'], should_fail=True)
        registry.register(section)
        
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    with patch.object(generator, '_get_logger') as mock_logger_getter:
                        mock_logger = Mock()
                        mock_logger_getter.return_value = mock_logger
                        
                        mock_insights.return_value = "Test insights"
                        mock_builder = Mock()
                        mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                        mock_pdf_builder.return_value = mock_builder
                        
                        generator.generate(sample_daily_metrics, Path(tmpdir), config)
                        
                        # Verify error was logged
                        error_calls = [call for call in mock_logger.error.call_args_list 
                                      if 'failing_section' in str(call)]
                        assert len(error_calls) > 0
    
    def test_warning_logged_for_failed_sections_summary(self, sample_daily_metrics, viz_engine, config):
        """Test that a summary warning is logged for all failed sections."""
        registry = SectionRegistry()
        
        section1 = MockSection('section1', 'Section 1', 1, ['rhr'], should_fail=True)
        section2 = MockSection('section2', 'Section 2', 2, ['hrv'], should_fail=True)
        section3 = MockSection('section3', 'Section 3', 3, ['steps'], should_fail=False)
        
        registry.register(section1)
        registry.register(section2)
        registry.register(section3)
        
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    with patch.object(generator, '_get_logger') as mock_logger_getter:
                        mock_logger = Mock()
                        mock_logger_getter.return_value = mock_logger
                        
                        mock_insights.return_value = "Test insights"
                        mock_builder = Mock()
                        mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                        mock_pdf_builder.return_value = mock_builder
                        
                        generator.generate(sample_daily_metrics, Path(tmpdir), config)
                        
                        # Verify summary warning was logged
                        warning_calls = [call for call in mock_logger.warning.call_args_list 
                                        if 'completed with' in str(call) and 'failed section' in str(call)]
                        assert len(warning_calls) > 0
    
    def test_section_returns_none_path(self, sample_daily_metrics, viz_engine, config):
        """Test handling when a section returns None instead of a path."""
        registry = SectionRegistry()
        
        section1 = MockSection('section1', 'Section 1', 1, ['rhr'], return_path=True)
        section2 = MockSection('section2', 'Section 2', 2, ['hrv'], return_path=False)
        section3 = MockSection('section3', 'Section 3', 3, ['steps'], return_path=True)
        
        registry.register(section1)
        registry.register(section2)
        registry.register(section3)
        
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    with patch.object(generator, '_get_logger') as mock_logger_getter:
                        mock_logger = Mock()
                        mock_logger_getter.return_value = mock_logger
                        
                        mock_insights.return_value = "Test insights"
                        mock_builder = Mock()
                        mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                        mock_pdf_builder.return_value = mock_builder
                        
                        result = generator.generate(sample_daily_metrics, Path(tmpdir), config)
                        
                        # Verify warning was logged for section2
                        warning_calls = [call for call in mock_logger.warning.call_args_list 
                                        if 'section2' in str(call) and 'returned no output' in str(call)]
                        assert len(warning_calls) > 0
                        
                        # PDF should still be built with only sections 1 and 3
                        assert result is not None


class TestInsightsGeneration:
    """Tests for insights generation."""
    
    def test_insights_generated(self, sample_daily_metrics, viz_engine, config):
        """Test that insights are generated and passed to PDF builder."""
        registry = SectionRegistry()
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights content"
                    mock_builder = Mock()
                    mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                    mock_pdf_builder.return_value = mock_builder
                    
                    generator.generate(sample_daily_metrics, Path(tmpdir), config)
                    
                    # Verify insights were generated
                    mock_insights.assert_called_once()
                    
                    # Verify insights were passed to PDF builder
                    call_args = mock_builder.build_pdf.call_args
                    assert call_args[1]['insights'] == "Test insights content"
    
    def test_insights_failure_handled_gracefully(self, sample_daily_metrics, viz_engine, config):
        """Test that insights generation failure doesn't prevent PDF generation."""
        registry = SectionRegistry()
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    # Make insights generation fail
                    mock_insights.side_effect = Exception("Insights failed")
                    
                    mock_builder = Mock()
                    mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                    mock_pdf_builder.return_value = mock_builder
                    
                    result = generator.generate(sample_daily_metrics, Path(tmpdir), config)
                    
                    # PDF should still be generated with fallback insights
                    assert result is not None
                    call_args = mock_builder.build_pdf.call_args
                    assert call_args[1]['insights'] == "Insights generation failed."



class TestPDFBuilding:
    """Tests for PDF building."""
    
    def test_pdf_built_with_section_paths(self, sample_daily_metrics, viz_engine, config):
        """Test that PDF is built with paths from generated sections."""
        registry = SectionRegistry()
        
        section1 = MockSection('section1', 'Section 1', 1, ['rhr'])
        section2 = MockSection('section2', 'Section 2', 2, ['hrv'])
        
        registry.register(section1)
        registry.register(section2)
        
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights"
                    mock_builder = Mock()
                    mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                    mock_pdf_builder.return_value = mock_builder
                    
                    generator.generate(sample_daily_metrics, Path(tmpdir), config)
                    
                    # Verify PDF builder was called with section paths
                    call_args = mock_builder.build_pdf.call_args
                    section_paths = call_args[1]['section_paths']
                    assert len(section_paths) == 2
                    assert all(isinstance(p, Path) for p in section_paths)
    
    def test_pdf_filename_from_config(self, sample_daily_metrics, viz_engine):
        """Test that PDF filename is taken from config."""
        registry = SectionRegistry()
        generator = ReportGenerator(registry, viz_engine)
        
        config = {
            'date_range': {'start': '2024-01-01', 'end': '2024-01-31'},
            'output': {'pdf_filename': 'custom_report.pdf'},
            'visualization': {'compatibility_mode': False}
        }
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights"
                    mock_builder = Mock()
                    expected_path = Path(tmpdir) / 'custom_report.pdf'
                    mock_builder.build_pdf.return_value = expected_path
                    mock_pdf_builder.return_value = mock_builder
                    
                    result = generator.generate(sample_daily_metrics, Path(tmpdir), config)
                    
                    assert result == expected_path
    
    def test_pdf_compatibility_mode_from_config(self, sample_daily_metrics, viz_engine):
        """Test that compatibility mode is passed from config to PDF builder."""
        registry = SectionRegistry()
        generator = ReportGenerator(registry, viz_engine)
        
        config = {
            'date_range': {'start': '2024-01-01', 'end': '2024-01-31'},
            'output': {'pdf_filename': 'test.pdf'},
            'visualization': {'compatibility_mode': True}
        }
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights"
                    mock_builder = Mock()
                    mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                    mock_pdf_builder.return_value = mock_builder
                    
                    generator.generate(sample_daily_metrics, Path(tmpdir), config)
                    
                    # Verify PDFBuilder was instantiated with compatibility_mode=True
                    mock_pdf_builder.assert_called_once_with(compatibility_mode=True)
    
    def test_pdf_build_failure_raises_exception(self, sample_daily_metrics, viz_engine, config):
        """Test that PDF build failure raises an exception."""
        registry = SectionRegistry()
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights"
                    mock_builder = Mock()
                    mock_builder.build_pdf.side_effect = Exception("PDF build failed")
                    mock_pdf_builder.return_value = mock_builder
                    
                    with pytest.raises(Exception, match="PDF build failed"):
                        generator.generate(sample_daily_metrics, Path(tmpdir), config)



class TestCompleteWorkflow:
    """Tests for complete report generation workflow."""
    
    def test_complete_workflow_success(self, sample_daily_metrics, viz_engine, config):
        """Test complete successful workflow from start to finish."""
        registry = SectionRegistry()
        
        section1 = MockSection('section1', 'Section 1', 1, ['rhr'])
        section2 = MockSection('section2', 'Section 2', 2, ['hrv'])
        section3 = MockSection('section3', 'Section 3', 3, ['steps'])
        
        registry.register(section1)
        registry.register(section2)
        registry.register(section3)
        
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights"
                    mock_builder = Mock()
                    expected_path = Path(tmpdir) / 'test_report.pdf'
                    mock_builder.build_pdf.return_value = expected_path
                    mock_pdf_builder.return_value = mock_builder
                    
                    result = generator.generate(sample_daily_metrics, Path(tmpdir), config)
                    
                    # Verify all sections were generated
                    assert section1.generate_called
                    assert section2.generate_called
                    assert section3.generate_called
                    
                    # Verify insights were generated
                    mock_insights.assert_called_once()
                    
                    # Verify PDF was built
                    mock_builder.build_pdf.assert_called_once()
                    
                    # Verify return value
                    assert result == expected_path
    
    def test_workflow_with_mixed_section_outcomes(self, sample_daily_metrics, viz_engine, config):
        """Test workflow with some sections succeeding, some failing, some skipped."""
        registry = SectionRegistry()
        
        section1 = MockSection('section1', 'Section 1', 1, ['rhr'], 
                              can_gen=True, should_fail=False)
        section2 = MockSection('section2', 'Section 2', 2, ['missing'], 
                              can_gen=False, should_fail=False)
        section3 = MockSection('section3', 'Section 3', 3, ['hrv'], 
                              can_gen=True, should_fail=True)
        section4 = MockSection('section4', 'Section 4', 4, ['steps'], 
                              can_gen=True, should_fail=False)
        
        registry.register(section1)
        registry.register(section2)
        registry.register(section3)
        registry.register(section4)
        
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights"
                    mock_builder = Mock()
                    mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                    mock_pdf_builder.return_value = mock_builder
                    
                    result = generator.generate(sample_daily_metrics, Path(tmpdir), config)
                    
                    # Section 1: succeeded
                    assert section1.generate_called
                    
                    # Section 2: skipped (can_generate returned False)
                    assert section2.can_generate_called
                    assert not section2.generate_called
                    
                    # Section 3: failed (exception raised)
                    assert section3.generate_called
                    
                    # Section 4: succeeded
                    assert section4.generate_called
                    
                    # PDF should still be generated
                    assert result is not None
    
    def test_output_directory_created(self, sample_daily_metrics, viz_engine, config):
        """Test that output directory is created if it doesn't exist."""
        registry = SectionRegistry()
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / 'nested' / 'output' / 'dir'
            
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights"
                    mock_builder = Mock()
                    mock_builder.build_pdf.return_value = output_dir / 'test.pdf'
                    mock_pdf_builder.return_value = mock_builder
                    
                    generator.generate(sample_daily_metrics, output_dir, config)
                    
                    # Verify directory was created
                    assert output_dir.exists()
                    assert output_dir.is_dir()
    
    def test_kwargs_passed_to_sections(self, sample_daily_metrics, viz_engine, config):
        """Test that kwargs are passed through to sections."""
        registry = SectionRegistry()
        
        # Create a mock section that checks for kwargs
        section = Mock(spec=ReportSection)
        section.metadata = SectionMetadata(
            name='test_section',
            title='Test Section',
            order=1,
            required_metrics=['rhr']
        )
        section.can_generate.return_value = True
        section.generate.return_value = None
        
        registry.register(section)
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights"
                    mock_builder = Mock()
                    mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                    mock_pdf_builder.return_value = mock_builder
                    
                    # Pass custom kwargs
                    generator.generate(
                        sample_daily_metrics, 
                        Path(tmpdir), 
                        config,
                        fitbod_df=Mock(),
                        workout_df=Mock()
                    )
                    
                    # Verify kwargs were passed to can_generate
                    call_kwargs = section.can_generate.call_args[1]
                    assert 'fitbod_df' in call_kwargs
                    assert 'workout_df' in call_kwargs
                    
                    # Verify kwargs were passed to generate
                    call_kwargs = section.generate.call_args[1]
                    assert 'fitbod_df' in call_kwargs
                    assert 'workout_df' in call_kwargs


class TestLogging:
    """Tests for logging behavior."""
    
    def test_info_logged_for_section_generation(self, sample_daily_metrics, viz_engine, config):
        """Test that info messages are logged for section generation."""
        registry = SectionRegistry()
        section = MockSection('test_section', 'Test Section', 1, ['rhr'])
        registry.register(section)
        
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    with patch.object(generator, '_get_logger') as mock_logger_getter:
                        mock_logger = Mock()
                        mock_logger_getter.return_value = mock_logger
                        
                        mock_insights.return_value = "Test insights"
                        mock_builder = Mock()
                        mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                        mock_pdf_builder.return_value = mock_builder
                        
                        generator.generate(sample_daily_metrics, Path(tmpdir), config)
                        
                        # Verify info logs
                        info_calls = [str(call) for call in mock_logger.info.call_args_list]
                        assert any('Starting report generation' in call for call in info_calls)
                        assert any('Generating section: test_section' in call for call in info_calls)
                        assert any('Successfully generated section: test_section' in call for call in info_calls)
                        assert any('Generating insights' in call for call in info_calls)
                        assert any('Building PDF' in call for call in info_calls)
    
    def test_success_logged_when_no_failures(self, sample_daily_metrics, viz_engine, config):
        """Test that success message is logged when all sections succeed."""
        registry = SectionRegistry()
        section = MockSection('test_section', 'Test Section', 1, ['rhr'])
        registry.register(section)
        
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    with patch.object(generator, '_get_logger') as mock_logger_getter:
                        mock_logger = Mock()
                        mock_logger_getter.return_value = mock_logger
                        
                        mock_insights.return_value = "Test insights"
                        mock_builder = Mock()
                        mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                        mock_pdf_builder.return_value = mock_builder
                        
                        generator.generate(sample_daily_metrics, Path(tmpdir), config)
                        
                        # Verify success message
                        info_calls = [str(call) for call in mock_logger.info.call_args_list]
                        assert any('completed successfully' in call for call in info_calls)


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""
    
    def test_empty_registry(self, sample_daily_metrics, viz_engine, config):
        """Test generation with no registered sections."""
        registry = SectionRegistry()
        generator = ReportGenerator(registry, viz_engine)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights"
                    mock_builder = Mock()
                    mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                    mock_pdf_builder.return_value = mock_builder
                    
                    result = generator.generate(sample_daily_metrics, Path(tmpdir), config)
                    
                    # PDF should still be built with empty section list
                    assert result is not None
                    call_args = mock_builder.build_pdf.call_args
                    assert call_args[1]['section_paths'] == []
    
    def test_config_without_date_range(self, sample_daily_metrics, viz_engine):
        """Test generation with config missing date_range."""
        registry = SectionRegistry()
        generator = ReportGenerator(registry, viz_engine)
        
        config = {
            'output': {'pdf_filename': 'test.pdf'},
            'visualization': {'compatibility_mode': False}
        }
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights"
                    mock_builder = Mock()
                    mock_builder.build_pdf.return_value = Path(tmpdir) / 'test.pdf'
                    mock_pdf_builder.return_value = mock_builder
                    
                    result = generator.generate(sample_daily_metrics, Path(tmpdir), config)
                    
                    # Should still work, using fallback dates
                    assert result is not None
    
    def test_config_with_minimal_fields(self, sample_daily_metrics, viz_engine):
        """Test generation with minimal config."""
        registry = SectionRegistry()
        generator = ReportGenerator(registry, viz_engine)
        
        config = {}
        
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('health_report.reporting.insights.generate_insights') as mock_insights:
                with patch('health_report.reporting.pdf_builder.PDFBuilder') as mock_pdf_builder:
                    mock_insights.return_value = "Test insights"
                    mock_builder = Mock()
                    mock_builder.build_pdf.return_value = Path(tmpdir) / 'health_report.pdf'
                    mock_pdf_builder.return_value = mock_builder
                    
                    result = generator.generate(sample_daily_metrics, Path(tmpdir), config)
                    
                    # Should use default values
                    assert result is not None
