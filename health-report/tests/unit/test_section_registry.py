"""Unit tests for section registry.

Tests cover:
- Section registration and retrieval
- Section ordering
- SectionMetadata creation
- Edge cases and boundary conditions

Requirements: 4.1, 4.4
"""

import pytest
from pathlib import Path
from typing import Optional

from health_report.reporting.generator import SectionRegistry
from health_report.reporting.sections.base import ReportSection, SectionMetadata
from health_report.processing.schema import DailyMetrics
from health_report.visualization.engine import VisualizationEngine


# Mock section for testing
class MockSection(ReportSection):
    """Mock section implementation for testing."""
    
    def __init__(self, name: str, title: str, order: int, required_metrics: list[str]):
        """Initialize mock section with metadata."""
        self._metadata = SectionMetadata(
            name=name,
            title=title,
            order=order,
            required_metrics=required_metrics
        )
    
    @property
    def metadata(self) -> SectionMetadata:
        """Return section metadata."""
        return self._metadata
    
    def can_generate(self, daily_metrics: DailyMetrics, **kwargs) -> bool:
        """Mock can_generate method."""
        return True
    
    def generate(
        self,
        daily_metrics: DailyMetrics,
        viz_engine: VisualizationEngine,
        output_dir: Path,
        **kwargs
    ) -> Optional[Path]:
        """Mock generate method."""
        return None


class TestSectionMetadata:
    """Tests for SectionMetadata data structure."""
    
    def test_create_section_metadata_minimal(self):
        """Test creating SectionMetadata with minimal required fields."""
        metadata = SectionMetadata(
            name='recovery_dashboard',
            title='Recovery Dashboard',
            order=1,
            required_metrics=['rhr', 'hrv']
        )
        
        assert metadata.name == 'recovery_dashboard'
        assert metadata.title == 'Recovery Dashboard'
        assert metadata.order == 1
        assert metadata.required_metrics == ['rhr', 'hrv']
        assert metadata.optional_metrics == []
    
    def test_create_section_metadata_with_optional_metrics(self):
        """Test creating SectionMetadata with optional metrics."""
        metadata = SectionMetadata(
            name='recovery_dashboard',
            title='Recovery Dashboard',
            order=1,
            required_metrics=['rhr', 'hrv'],
            optional_metrics=['vo2max', 'wrist_temp_delta']
        )
        
        assert metadata.optional_metrics == ['vo2max', 'wrist_temp_delta']
    
    def test_section_metadata_with_empty_required_metrics(self):
        """Test SectionMetadata with empty required metrics list."""
        metadata = SectionMetadata(
            name='summary',
            title='Summary',
            order=0,
            required_metrics=[]
        )
        
        assert metadata.required_metrics == []
        assert isinstance(metadata.required_metrics, list)
    
    def test_section_metadata_with_many_required_metrics(self):
        """Test SectionMetadata with many required metrics."""
        metrics = ['rhr', 'hrv', 'vo2max', 'weight_kg', 'body_fat_pct', 
                   'sleep_total_min', 'steps', 'active_cal']
        metadata = SectionMetadata(
            name='comprehensive',
            title='Comprehensive Analysis',
            order=5,
            required_metrics=metrics
        )
        
        assert len(metadata.required_metrics) == 8
        assert metadata.required_metrics == metrics
    
    def test_section_metadata_order_zero(self):
        """Test SectionMetadata with order 0."""
        metadata = SectionMetadata(
            name='first',
            title='First Section',
            order=0,
            required_metrics=['rhr']
        )
        
        assert metadata.order == 0
    
    def test_section_metadata_negative_order(self):
        """Test SectionMetadata with negative order."""
        metadata = SectionMetadata(
            name='preface',
            title='Preface',
            order=-1,
            required_metrics=[]
        )
        
        assert metadata.order == -1


class TestSectionRegistry:
    """Tests for SectionRegistry."""
    
    def test_create_empty_registry(self):
        """Test creating an empty SectionRegistry."""
        registry = SectionRegistry()
        
        assert isinstance(registry, SectionRegistry)
        assert registry.list_sections() == []
    
    def test_register_single_section(self):
        """Test registering a single section."""
        registry = SectionRegistry()
        section = MockSection('recovery', 'Recovery Dashboard', 1, ['rhr', 'hrv'])
        
        registry.register(section)
        
        sections = registry.list_sections()
        assert len(sections) == 1
        assert sections[0] is section
    
    def test_register_multiple_sections(self):
        """Test registering multiple sections."""
        registry = SectionRegistry()
        section1 = MockSection('recovery', 'Recovery Dashboard', 1, ['rhr'])
        section2 = MockSection('sleep', 'Sleep Analysis', 2, ['sleep_total_min'])
        section3 = MockSection('training', 'Training Load', 3, ['workout_load'])
        
        registry.register(section1)
        registry.register(section2)
        registry.register(section3)
        
        sections = registry.list_sections()
        assert len(sections) == 3
    
    def test_get_registered_section(self):
        """Test retrieving a registered section by name."""
        registry = SectionRegistry()
        section = MockSection('recovery', 'Recovery Dashboard', 1, ['rhr', 'hrv'])
        
        registry.register(section)
        
        retrieved = registry.get('recovery')
        assert retrieved is section
        assert isinstance(retrieved, MockSection)
    
    def test_get_nonexistent_section_returns_none(self):
        """Test that getting a nonexistent section returns None."""
        registry = SectionRegistry()
        
        result = registry.get('nonexistent_section')
        
        assert result is None
    
    def test_get_section_after_registering_multiple(self):
        """Test retrieving specific section after registering multiple."""
        registry = SectionRegistry()
        section1 = MockSection('recovery', 'Recovery Dashboard', 1, ['rhr'])
        section2 = MockSection('sleep', 'Sleep Analysis', 2, ['sleep_total_min'])
        section3 = MockSection('training', 'Training Load', 3, ['workout_load'])
        
        registry.register(section1)
        registry.register(section2)
        registry.register(section3)
        
        retrieved = registry.get('sleep')
        assert retrieved is section2
        assert retrieved.metadata.name == 'sleep'
    
    def test_list_sections_returns_sorted_by_order(self):
        """Test that list_sections returns sections sorted by order property."""
        registry = SectionRegistry()
        
        # Register sections in non-sequential order
        section3 = MockSection('training', 'Training Load', 3, ['workout_load'])
        section1 = MockSection('recovery', 'Recovery Dashboard', 1, ['rhr'])
        section2 = MockSection('sleep', 'Sleep Analysis', 2, ['sleep_total_min'])
        
        registry.register(section3)
        registry.register(section1)
        registry.register(section2)
        
        sections = registry.list_sections()
        
        assert len(sections) == 3
        assert sections[0].metadata.order == 1
        assert sections[1].metadata.order == 2
        assert sections[2].metadata.order == 3
        assert sections[0].metadata.name == 'recovery'
        assert sections[1].metadata.name == 'sleep'
        assert sections[2].metadata.name == 'training'
    
    def test_list_sections_with_non_sequential_orders(self):
        """Test list_sections with non-sequential order values."""
        registry = SectionRegistry()
        
        section1 = MockSection('first', 'First', 1, [])
        section2 = MockSection('fifth', 'Fifth', 5, [])
        section3 = MockSection('tenth', 'Tenth', 10, [])
        
        registry.register(section2)
        registry.register(section3)
        registry.register(section1)
        
        sections = registry.list_sections()
        
        assert sections[0].metadata.order == 1
        assert sections[1].metadata.order == 5
        assert sections[2].metadata.order == 10
    
    def test_list_sections_with_duplicate_orders(self):
        """Test list_sections with duplicate order values (stable sort)."""
        registry = SectionRegistry()
        
        section1 = MockSection('first', 'First', 1, [])
        section2 = MockSection('second', 'Second', 1, [])
        section3 = MockSection('third', 'Third', 2, [])
        
        registry.register(section1)
        registry.register(section2)
        registry.register(section3)
        
        sections = registry.list_sections()
        
        # Both sections with order 1 should come before order 2
        assert sections[0].metadata.order == 1
        assert sections[1].metadata.order == 1
        assert sections[2].metadata.order == 2
    
    def test_list_sections_with_negative_orders(self):
        """Test list_sections with negative order values."""
        registry = SectionRegistry()
        
        section1 = MockSection('preface', 'Preface', -1, [])
        section2 = MockSection('intro', 'Introduction', 0, [])
        section3 = MockSection('main', 'Main Content', 1, [])
        
        registry.register(section3)
        registry.register(section1)
        registry.register(section2)
        
        sections = registry.list_sections()
        
        assert sections[0].metadata.order == -1
        assert sections[1].metadata.order == 0
        assert sections[2].metadata.order == 1
    
    def test_list_sections_empty_registry(self):
        """Test that list_sections returns empty list for empty registry."""
        registry = SectionRegistry()
        
        sections = registry.list_sections()
        
        assert sections == []
        assert isinstance(sections, list)
    
    def test_registry_isolation(self):
        """Test that multiple registries are independent."""
        registry1 = SectionRegistry()
        registry2 = SectionRegistry()
        
        section1 = MockSection('recovery', 'Recovery', 1, ['rhr'])
        section2 = MockSection('sleep', 'Sleep', 2, ['sleep_total_min'])
        
        registry1.register(section1)
        registry2.register(section2)
        
        assert len(registry1.list_sections()) == 1
        assert len(registry2.list_sections()) == 1
        assert registry1.get('recovery') is section1
        assert registry1.get('sleep') is None
        assert registry2.get('sleep') is section2
        assert registry2.get('recovery') is None
    
    def test_register_section_with_same_name_overwrites(self):
        """Test that registering a section with the same name overwrites the previous one."""
        registry = SectionRegistry()
        
        section1 = MockSection('recovery', 'Recovery v1', 1, ['rhr'])
        section2 = MockSection('recovery', 'Recovery v2', 2, ['hrv'])
        
        registry.register(section1)
        registry.register(section2)
        
        sections = registry.list_sections()
        assert len(sections) == 1
        assert sections[0] is section2
        assert sections[0].metadata.title == 'Recovery v2'
        assert sections[0].metadata.order == 2
    
    def test_register_preserves_section_reference(self):
        """Test that registry preserves the exact section reference."""
        registry = SectionRegistry()
        section = MockSection('recovery', 'Recovery', 1, ['rhr'])
        
        registry.register(section)
        
        retrieved = registry.get('recovery')
        assert retrieved is section  # Same object reference
    
    def test_list_sections_returns_new_list(self):
        """Test that list_sections returns a new list each time."""
        registry = SectionRegistry()
        section = MockSection('recovery', 'Recovery', 1, ['rhr'])
        
        registry.register(section)
        
        list1 = registry.list_sections()
        list2 = registry.list_sections()
        
        assert list1 == list2
        assert list1 is not list2  # Different list objects
    
    def test_register_many_sections_maintains_order(self):
        """Test registering many sections maintains correct ordering."""
        registry = SectionRegistry()
        
        # Register 10 sections in random order
        sections = [
            MockSection(f'section_{i}', f'Section {i}', i, [])
            for i in [5, 2, 8, 1, 9, 3, 7, 4, 6, 0]
        ]
        
        for section in sections:
            registry.register(section)
        
        sorted_sections = registry.list_sections()
        
        assert len(sorted_sections) == 10
        for i in range(10):
            assert sorted_sections[i].metadata.order == i


class TestMockSection:
    """Tests for MockSection implementation."""
    
    def test_mock_section_implements_interface(self):
        """Test that MockSection properly implements ReportSection interface."""
        section = MockSection('test', 'Test Section', 1, ['rhr'])
        
        assert isinstance(section, ReportSection)
        assert hasattr(section, 'metadata')
        assert hasattr(section, 'can_generate')
        assert hasattr(section, 'generate')
    
    def test_mock_section_metadata_property(self):
        """Test that MockSection metadata property returns correct metadata."""
        section = MockSection('recovery', 'Recovery Dashboard', 1, ['rhr', 'hrv'])
        
        metadata = section.metadata
        
        assert isinstance(metadata, SectionMetadata)
        assert metadata.name == 'recovery'
        assert metadata.title == 'Recovery Dashboard'
        assert metadata.order == 1
        assert metadata.required_metrics == ['rhr', 'hrv']
    
    def test_mock_section_can_generate_returns_bool(self):
        """Test that can_generate returns boolean."""
        section = MockSection('test', 'Test', 1, ['rhr'])
        
        result = section.can_generate(None)
        
        assert isinstance(result, bool)
        assert result is True
    
    def test_mock_section_generate_returns_optional_path(self):
        """Test that generate returns Optional[Path]."""
        section = MockSection('test', 'Test', 1, ['rhr'])
        
        result = section.generate(None, None, Path('.'))
        
        assert result is None or isinstance(result, Path)


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""
    
    def test_section_with_very_long_name(self):
        """Test section with very long name."""
        long_name = 'a' * 1000
        section = MockSection(long_name, 'Title', 1, [])
        registry = SectionRegistry()
        
        registry.register(section)
        
        retrieved = registry.get(long_name)
        assert retrieved is section
    
    def test_section_with_special_characters_in_name(self):
        """Test section with special characters in name."""
        section = MockSection('recovery-dashboard_v2', 'Recovery', 1, [])
        registry = SectionRegistry()
        
        registry.register(section)
        
        retrieved = registry.get('recovery-dashboard_v2')
        assert retrieved is section
    
    def test_section_with_unicode_in_name(self):
        """Test section with unicode characters in name."""
        section = MockSection('récupération', 'Récupération', 1, [])
        registry = SectionRegistry()
        
        registry.register(section)
        
        retrieved = registry.get('récupération')
        assert retrieved is section
    
    def test_section_with_very_large_order(self):
        """Test section with very large order value."""
        section = MockSection('last', 'Last Section', 1000000, [])
        registry = SectionRegistry()
        
        registry.register(section)
        
        sections = registry.list_sections()
        assert sections[0].metadata.order == 1000000
    
    def test_section_with_very_negative_order(self):
        """Test section with very negative order value."""
        section = MockSection('first', 'First Section', -1000000, [])
        registry = SectionRegistry()
        
        registry.register(section)
        
        sections = registry.list_sections()
        assert sections[0].metadata.order == -1000000
    
    def test_section_with_empty_name(self):
        """Test section with empty name string."""
        section = MockSection('', 'Empty Name', 1, [])
        registry = SectionRegistry()
        
        registry.register(section)
        
        retrieved = registry.get('')
        assert retrieved is section
    
    def test_section_with_many_required_metrics(self):
        """Test section with many required metrics."""
        metrics = [f'metric_{i}' for i in range(100)]
        section = MockSection('comprehensive', 'Comprehensive', 1, metrics)
        registry = SectionRegistry()
        
        registry.register(section)
        
        retrieved = registry.get('comprehensive')
        assert len(retrieved.metadata.required_metrics) == 100
    
    def test_list_sections_with_mixed_order_types(self):
        """Test list_sections with mixed positive, negative, and zero orders."""
        registry = SectionRegistry()
        
        sections = [
            MockSection('neg', 'Negative', -5, []),
            MockSection('zero', 'Zero', 0, []),
            MockSection('pos', 'Positive', 5, []),
            MockSection('neg2', 'Negative 2', -10, []),
            MockSection('pos2', 'Positive 2', 10, [])
        ]
        
        for section in sections:
            registry.register(section)
        
        sorted_sections = registry.list_sections()
        orders = [s.metadata.order for s in sorted_sections]
        
        assert orders == [-10, -5, 0, 5, 10]
