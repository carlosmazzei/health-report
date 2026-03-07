"""PDF assembly for health report.

This module assembles section images into a multi-page PDF report with
title page, insights page, and section pages.
"""

from datetime import datetime
from pathlib import Path
from typing import List, Optional

from PIL import Image, ImageDraw, ImageFont
from health_report.utils.logging import get_logger

logger = get_logger("PDFBuilder")


class PDFBuilder:
    """Assembles section images into a multi-page PDF report."""
    
    def __init__(self, compatibility_mode: bool = False):
        """
        Initialize PDF builder.
        
        Args:
            compatibility_mode: If True, ensures byte-identical output for
                              regression testing by using deterministic settings
        """
        self.compatibility_mode = compatibility_mode
        # Standard page size (US Letter: 8.5" x 11" at 150 DPI)
        self.page_width = 1275  # 8.5 * 150
        self.page_height = 1650  # 11 * 150
        self.dpi = 150
    
    def build_pdf(
        self,
        section_paths: List[Path],
        insights: str,
        output_path: Path,
        start_date: datetime,
        end_date: datetime,
        metadata: Optional[dict] = None
    ) -> Path:
        """
        Assemble section images into a multi-page PDF.
        
        Args:
            section_paths: List of paths to section PNG images
            insights: Text insights to display on insights page
            output_path: Path where PDF should be saved
            start_date: Start date of the reporting period
            end_date: End date of the reporting period
            metadata: Optional metadata dict with additional info
            
        Returns:
            Path to the generated PDF file
        """
        logger.info(f"Building PDF with {len(section_paths)} sections")
        pages = []
        
        # Create title page
        logger.info("Creating title page")
        title_page = self._create_title_page(start_date, end_date, metadata)
        pages.append(title_page)
        
        # Create insights page
        logger.info("Creating insights page")
        insights_page = self._create_insights_page(insights)
        pages.append(insights_page)
        
        # Add section pages
        loaded_sections = 0
        for section_path in section_paths:
            if section_path.exists():
                section_page = self._load_and_resize_section(section_path)
                pages.append(section_page)
                loaded_sections += 1
            else:
                logger.warning(f"Section file not found: {section_path}")
        
        logger.info(f"Loaded {loaded_sections}/{len(section_paths)} section images")
        
        # Save as PDF
        if pages:
            # Convert all pages to RGB mode (required for PDF)
            pages_rgb = [page.convert('RGB') for page in pages]
            
            # Save multi-page PDF
            logger.info(f"Saving PDF to {output_path}")
            pages_rgb[0].save(
                output_path,
                save_all=True,
                append_images=pages_rgb[1:],
                resolution=self.dpi,
                quality=95 if not self.compatibility_mode else 100
            )
            logger.info(f"PDF generated successfully: {output_path} ({len(pages)} pages)")
        else:
            logger.error("No pages to save - PDF generation failed")
        
        return output_path
    
    def _create_title_page(
        self,
        start_date: datetime,
        end_date: datetime,
        metadata: Optional[dict] = None
    ) -> Image.Image:
        """
        Create title page with report metadata.
        
        Args:
            start_date: Start date of the reporting period
            end_date: End date of the reporting period
            metadata: Optional metadata dict
            
        Returns:
            PIL Image of the title page
        """
        # Create blank white page
        page = Image.new('RGB', (self.page_width, self.page_height), 'white')
        draw = ImageDraw.Draw(page)
        
        # Try to load fonts, fall back to default if not available
        try:
            title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 60)
            subtitle_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 36)
            body_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
        except (OSError, IOError):
            # Fall back to default font
            title_font = ImageFont.load_default()
            subtitle_font = ImageFont.load_default()
            body_font = ImageFont.load_default()
        
        # Calculate center position
        center_x = self.page_width // 2
        
        # Draw title
        title = "Health Report"
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        draw.text(
            (center_x - title_width // 2, 400),
            title,
            fill='#2C3E50',
            font=title_font
        )
        
        # Draw subtitle
        subtitle = "Apple Health + Watch Ultra 2 + Fitbod"
        subtitle_bbox = draw.textbbox((0, 0), subtitle, font=subtitle_font)
        subtitle_width = subtitle_bbox[2] - subtitle_bbox[0]
        draw.text(
            (center_x - subtitle_width // 2, 500),
            subtitle,
            fill='#34495E',
            font=subtitle_font
        )
        
        # Draw date range
        days = (end_date - start_date).days + 1
        date_text = f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}"
        date_bbox = draw.textbbox((0, 0), date_text, font=body_font)
        date_width = date_bbox[2] - date_bbox[0]
        draw.text(
            (center_x - date_width // 2, 600),
            date_text,
            fill='#7F8C8D',
            font=body_font
        )
        
        # Draw days count
        days_text = f"({days} days)"
        days_bbox = draw.textbbox((0, 0), days_text, font=body_font)
        days_width = days_bbox[2] - days_bbox[0]
        draw.text(
            (center_x - days_width // 2, 640),
            days_text,
            fill='#7F8C8D',
            font=body_font
        )
        
        # Draw version info if provided
        if metadata and 'version' in metadata:
            version_text = f"Version {metadata['version']}"
            version_bbox = draw.textbbox((0, 0), version_text, font=body_font)
            version_width = version_bbox[2] - version_bbox[0]
            draw.text(
                (center_x - version_width // 2, 1400),
                version_text,
                fill='#95A5A6',
                font=body_font
            )
        
        # Draw generation timestamp if not in compatibility mode
        if not self.compatibility_mode:
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            timestamp_text = f"Generated: {timestamp}"
            timestamp_bbox = draw.textbbox((0, 0), timestamp_text, font=body_font)
            timestamp_width = timestamp_bbox[2] - timestamp_bbox[0]
            draw.text(
                (center_x - timestamp_width // 2, 1450),
                timestamp_text,
                fill='#BDC3C7',
                font=body_font
            )
        
        return page
    
    def _create_insights_page(self, insights: str) -> Image.Image:
        """
        Create insights page with text insights.
        
        Args:
            insights: Multi-line text insights
            
        Returns:
            PIL Image of the insights page
        """
        # Create blank white page
        page = Image.new('RGB', (self.page_width, self.page_height), 'white')
        draw = ImageDraw.Draw(page)
        
        # Try to load monospace font for insights
        try:
            text_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 16)
        except (OSError, IOError):
            # Fall back to default font
            text_font = ImageFont.load_default()
        
        # Draw insights text
        # Split into lines and draw each line
        lines = insights.split('\n')
        y_position = 80
        line_height = 22
        
        for line in lines:
            # Truncate long lines to fit page width
            max_chars = 90  # Approximate characters that fit
            if len(line) > max_chars:
                line = line[:max_chars - 3] + "..."
            
            draw.text(
                (60, y_position),
                line,
                fill='#2C3E50',
                font=text_font
            )
            y_position += line_height
            
            # Stop if we run out of space
            if y_position > self.page_height - 100:
                break
        
        return page
    
    def _load_and_resize_section(self, section_path: Path) -> Image.Image:
        """
        Load a section image and resize to fit page if needed.
        
        Args:
            section_path: Path to section PNG image
            
        Returns:
            PIL Image resized to fit page
        """
        # Load image
        img = Image.open(section_path)
        
        # Convert to RGB if needed
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Resize if image is larger than page
        if img.width > self.page_width or img.height > self.page_height:
            # Calculate scaling factor to fit within page
            width_scale = self.page_width / img.width
            height_scale = self.page_height / img.height
            scale = min(width_scale, height_scale)
            
            new_width = int(img.width * scale)
            new_height = int(img.height * scale)
            
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # If image is smaller than page, center it on a white page
        if img.width < self.page_width or img.height < self.page_height:
            page = Image.new('RGB', (self.page_width, self.page_height), 'white')
            x_offset = (self.page_width - img.width) // 2
            y_offset = (self.page_height - img.height) // 2
            page.paste(img, (x_offset, y_offset))
            return page
        
        return img
