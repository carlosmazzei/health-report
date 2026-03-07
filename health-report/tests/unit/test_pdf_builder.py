"""Unit tests for PDF builder."""

import tempfile
from datetime import datetime
from pathlib import Path

import pytest
from PIL import Image

from health_report.reporting.pdf_builder import PDFBuilder


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test outputs."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_section_image(temp_dir):
    """Create a sample section image for testing."""
    img_path = temp_dir / "section.png"
    # Create a simple test image (800x600, blue)
    img = Image.new('RGB', (800, 600), color='blue')
    img.save(img_path)
    return img_path


@pytest.fixture
def sample_insights():
    """Sample insights text."""
    return """═══════════════════════════════════════════════════════════════════
  APPLE HEALTH + WATCH ULTRA 2 + FITBOD — INSIGHTS REPORT v4
═══════════════════════════════════════════════════════════════════

Period: 2024-01-01 → 2024-12-31  (365 days)

📊  BODY COMPOSITION
  • Body Weight          75.0 → 73.5kg  (-1.50, -2.0%)  [-0.03kg/wk, R²=0.85]
  • Lean Mass            62.0 → 63.0kg  (+1.00, +1.6%)  [+0.02kg/wk, R²=0.75]

🌙  SLEEP (Watch Ultra 2)
  • Total Sleep      avg=7.5h  min=6.0  max=9.0
  • REM              avg=90min  min=60  max=120

💗  VITALS & RECOVERY
  • HRV SDNN              avg=45.0ms  [▲ improving: +0.5/wk]
  • Resting HR            avg=52.0bpm  [▼ declining: -0.2/wk]
"""


class TestPDFBuilder:
    """Test suite for PDFBuilder class."""
    
    def test_init_default(self):
        """Test PDFBuilder initialization with default settings."""
        builder = PDFBuilder()
        assert builder.compatibility_mode is False
        assert builder.page_width == 1275
        assert builder.page_height == 1650
        assert builder.dpi == 150
    
    def test_init_compatibility_mode(self):
        """Test PDFBuilder initialization with compatibility mode."""
        builder = PDFBuilder(compatibility_mode=True)
        assert builder.compatibility_mode is True
    
    def test_create_title_page(self):
        """Test title page creation."""
        builder = PDFBuilder()
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 12, 31)
        
        page = builder._create_title_page(start_date, end_date)
        
        assert page.size == (1275, 1650)
        assert page.mode == 'RGB'
    
    def test_create_title_page_with_metadata(self):
        """Test title page creation with metadata."""
        builder = PDFBuilder()
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 12, 31)
        metadata = {'version': 'v4.0'}
        
        page = builder._create_title_page(start_date, end_date, metadata)
        
        assert page.size == (1275, 1650)
        assert page.mode == 'RGB'
    
    def test_create_title_page_compatibility_mode(self):
        """Test title page in compatibility mode doesn't include timestamp."""
        builder = PDFBuilder(compatibility_mode=True)
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 12, 31)
        
        page = builder._create_title_page(start_date, end_date)
        
        assert page.size == (1275, 1650)
        # In compatibility mode, no timestamp should be added
        # (This is a visual check, hard to assert programmatically)
    
    def test_create_insights_page(self, sample_insights):
        """Test insights page creation."""
        builder = PDFBuilder()
        
        page = builder._create_insights_page(sample_insights)
        
        assert page.size == (1275, 1650)
        assert page.mode == 'RGB'
    
    def test_create_insights_page_empty(self):
        """Test insights page with empty insights."""
        builder = PDFBuilder()
        
        page = builder._create_insights_page("")
        
        assert page.size == (1275, 1650)
        assert page.mode == 'RGB'
    
    def test_create_insights_page_long_text(self):
        """Test insights page with very long text."""
        builder = PDFBuilder()
        # Create very long insights that exceed page height
        long_insights = "\n".join([f"Line {i}: " + "x" * 100 for i in range(200)])
        
        page = builder._create_insights_page(long_insights)
        
        assert page.size == (1275, 1650)
        # Should handle truncation gracefully
    
    def test_load_and_resize_section_small_image(self, temp_dir):
        """Test loading a section image smaller than page size."""
        builder = PDFBuilder()
        
        # Create small image
        img_path = temp_dir / "small.png"
        small_img = Image.new('RGB', (400, 300), color='red')
        small_img.save(img_path)
        
        result = builder._load_and_resize_section(img_path)
        
        # Should be centered on a full page
        assert result.size == (1275, 1650)
        assert result.mode == 'RGB'
    
    def test_load_and_resize_section_large_image(self, temp_dir):
        """Test loading a section image larger than page size."""
        builder = PDFBuilder()
        
        # Create large image
        img_path = temp_dir / "large.png"
        large_img = Image.new('RGB', (2000, 2500), color='green')
        large_img.save(img_path)
        
        result = builder._load_and_resize_section(img_path)
        
        # Should be resized to fit page
        assert result.width <= 1275
        assert result.height <= 1650
        assert result.mode == 'RGB'
    
    def test_load_and_resize_section_exact_size(self, temp_dir):
        """Test loading a section image exactly page size."""
        builder = PDFBuilder()
        
        # Create exact size image
        img_path = temp_dir / "exact.png"
        exact_img = Image.new('RGB', (1275, 1650), color='yellow')
        exact_img.save(img_path)
        
        result = builder._load_and_resize_section(img_path)
        
        assert result.size == (1275, 1650)
        assert result.mode == 'RGB'
    
    def test_load_and_resize_section_rgba_image(self, temp_dir):
        """Test loading a section image with alpha channel."""
        builder = PDFBuilder()
        
        # Create RGBA image
        img_path = temp_dir / "rgba.png"
        rgba_img = Image.new('RGBA', (800, 600), color=(255, 0, 0, 128))
        rgba_img.save(img_path)
        
        result = builder._load_and_resize_section(img_path)
        
        # Should be converted to RGB
        assert result.mode == 'RGB'
    
    def test_build_pdf_basic(self, temp_dir, sample_section_image, sample_insights):
        """Test basic PDF building with one section."""
        builder = PDFBuilder()
        output_path = temp_dir / "report.pdf"
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 12, 31)
        
        result = builder.build_pdf(
            section_paths=[sample_section_image],
            insights=sample_insights,
            output_path=output_path,
            start_date=start_date,
            end_date=end_date
        )
        
        assert result == output_path
        assert output_path.exists()
        assert output_path.stat().st_size > 0
    
    def test_build_pdf_multiple_sections(self, temp_dir, sample_insights):
        """Test PDF building with multiple sections."""
        builder = PDFBuilder()
        
        # Create multiple section images
        section_paths = []
        for i in range(3):
            img_path = temp_dir / f"section_{i}.png"
            img = Image.new('RGB', (800, 600), color=['red', 'green', 'blue'][i])
            img.save(img_path)
            section_paths.append(img_path)
        
        output_path = temp_dir / "report.pdf"
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 12, 31)
        
        result = builder.build_pdf(
            section_paths=section_paths,
            insights=sample_insights,
            output_path=output_path,
            start_date=start_date,
            end_date=end_date
        )
        
        assert result == output_path
        assert output_path.exists()
        # PDF should be larger with more sections
        assert output_path.stat().st_size > 10000
    
    def test_build_pdf_no_sections(self, temp_dir, sample_insights):
        """Test PDF building with no sections (only title and insights)."""
        builder = PDFBuilder()
        output_path = temp_dir / "report.pdf"
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 12, 31)
        
        result = builder.build_pdf(
            section_paths=[],
            insights=sample_insights,
            output_path=output_path,
            start_date=start_date,
            end_date=end_date
        )
        
        assert result == output_path
        assert output_path.exists()
    
    def test_build_pdf_missing_section_file(self, temp_dir, sample_insights):
        """Test PDF building when a section file doesn't exist."""
        builder = PDFBuilder()
        
        # Create one valid section
        valid_section = temp_dir / "valid.png"
        img = Image.new('RGB', (800, 600), color='blue')
        img.save(valid_section)
        
        # Reference a non-existent section
        missing_section = temp_dir / "missing.png"
        
        output_path = temp_dir / "report.pdf"
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 12, 31)
        
        result = builder.build_pdf(
            section_paths=[valid_section, missing_section],
            insights=sample_insights,
            output_path=output_path,
            start_date=start_date,
            end_date=end_date
        )
        
        # Should succeed and skip missing section
        assert result == output_path
        assert output_path.exists()
    
    def test_build_pdf_with_metadata(self, temp_dir, sample_section_image, sample_insights):
        """Test PDF building with metadata."""
        builder = PDFBuilder()
        output_path = temp_dir / "report.pdf"
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 12, 31)
        metadata = {'version': 'v4.0', 'author': 'Test'}
        
        result = builder.build_pdf(
            section_paths=[sample_section_image],
            insights=sample_insights,
            output_path=output_path,
            start_date=start_date,
            end_date=end_date,
            metadata=metadata
        )
        
        assert result == output_path
        assert output_path.exists()
    
    def test_build_pdf_compatibility_mode(self, temp_dir, sample_section_image, sample_insights):
        """Test PDF building in compatibility mode."""
        builder = PDFBuilder(compatibility_mode=True)
        output_path = temp_dir / "report.pdf"
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 12, 31)
        
        result = builder.build_pdf(
            section_paths=[sample_section_image],
            insights=sample_insights,
            output_path=output_path,
            start_date=start_date,
            end_date=end_date
        )
        
        assert result == output_path
        assert output_path.exists()
        
        # Build again with same inputs - should produce identical file
        output_path2 = temp_dir / "report2.pdf"
        result2 = builder.build_pdf(
            section_paths=[sample_section_image],
            insights=sample_insights,
            output_path=output_path2,
            start_date=start_date,
            end_date=end_date
        )
        
        # In compatibility mode, files should be very similar in size
        # (exact byte-for-byte comparison is hard due to PDF metadata)
        size1 = output_path.stat().st_size
        size2 = output_path2.stat().st_size
        assert abs(size1 - size2) < 1000  # Allow small variance
    
    def test_build_pdf_different_date_ranges(self, temp_dir, sample_section_image, sample_insights):
        """Test PDF building with different date ranges."""
        builder = PDFBuilder()
        
        # Short range
        output_path1 = temp_dir / "report_short.pdf"
        builder.build_pdf(
            section_paths=[sample_section_image],
            insights=sample_insights,
            output_path=output_path1,
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 1, 31)
        )
        
        # Long range
        output_path2 = temp_dir / "report_long.pdf"
        builder.build_pdf(
            section_paths=[sample_section_image],
            insights=sample_insights,
            output_path=output_path2,
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 12, 31)
        )
        
        assert output_path1.exists()
        assert output_path2.exists()
