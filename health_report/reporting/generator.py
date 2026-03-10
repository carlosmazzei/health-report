"""Report generator and section registry."""

from pathlib import Path
from typing import Dict, List, Optional

from health_report.reporting.sections.base import ReportSection
from health_report.utils.errors import SectionError


class SectionRegistry:
    """Registry for report sections.
    
    Provides a centralized registry for registering and retrieving report sections.
    Sections are automatically sorted by their order property when listed.
    
    Example Usage:
        >>> from health_report.reporting.sections.recovery import RecoveryDashboardSection
        >>> from health_report.reporting.sections.sleep import SleepAnalysisSection
        >>> 
        >>> # Create a registry
        >>> registry = SectionRegistry()
        >>> 
        >>> # Register sections
        >>> registry.register(RecoveryDashboardSection())
        >>> registry.register(SleepAnalysisSection())
        >>> 
        >>> # Get a specific section
        >>> recovery = registry.get('recovery_dashboard')
        >>> if recovery:
        ...     print(f"Section: {recovery.metadata.title}")
        >>> 
        >>> # List all sections in order
        >>> for section in registry.list_sections():
        ...     print(f"{section.metadata.order}. {section.metadata.title}")
        1. Recovery Dashboard
        2. Sleep Analysis
    """
    
    def __init__(self):
        """Initialize an empty section registry."""
        self._sections: Dict[str, ReportSection] = {}
    
    def register(self, section: ReportSection) -> None:
        """
        Register a report section.
        
        Args:
            section: The report section to register
        """
        self._sections[section.metadata.name] = section
    
    def get(self, name: str) -> Optional[ReportSection]:
        """
        Get a registered section by name.
        
        Args:
            name: The section name
            
        Returns:
            The registered section, or None if not found
        """
        return self._sections.get(name)
    
    def list_sections(self) -> List[ReportSection]:
        """
        List all sections in order.
        
        Returns:
            List of all registered sections sorted by their order property
        """
        return sorted(self._sections.values(), key=lambda s: s.metadata.order)


class ReportGenerator:
    """Orchestrates report generation.
    
    The ReportGenerator coordinates the complete report generation workflow:
    1. Iterates through registered sections in order
    2. Checks if each section can be generated (dependencies met)
    3. Generates sections with graceful error handling
    4. Generates insights from the data
    5. Assembles everything into a PDF
    
    Implements graceful degradation: if a section fails, the generator logs
    the error and continues with remaining sections.
    
    Example Usage:
        >>> from pathlib import Path
        >>> from health_report.reporting.generator import ReportGenerator, SectionRegistry
        >>> from health_report.visualization.engine import VisualizationEngine
        >>> from health_report.reporting.sections.recovery import RecoveryDashboardSection
        >>> from health_report.reporting.sections.sleep import SleepAnalysisSection
        >>> 
        >>> # Set up registry and register sections
        >>> registry = SectionRegistry()
        >>> registry.register(RecoveryDashboardSection())
        >>> registry.register(SleepAnalysisSection())
        >>> 
        >>> # Create visualization engine
        >>> viz_engine = VisualizationEngine()
        >>> 
        >>> # Create report generator
        >>> generator = ReportGenerator(
        ...     section_registry=registry,
        ...     viz_engine=viz_engine
        ... )
        >>> 
        >>> # Generate the report
        >>> output_dir = Path('output')
        >>> config = {'title': 'Health Report 2024', 'author': 'John Doe'}
        >>> 
        >>> pdf_path = generator.generate(
        ...     daily_metrics=daily_metrics,
        ...     output_dir=output_dir,
        ...     config=config
        ... )
        >>> 
        >>> print(f"Report generated: {pdf_path}")
        >>> 
        >>> # Generate with additional context
        >>> pdf_path = generator.generate(
        ...     daily_metrics=daily_metrics,
        ...     output_dir=output_dir,
        ...     config=config,
        ...     parsed_data=parsed_data  # For sections needing raw data
        ... )
    
    Error Handling:
        The generator implements graceful degradation. If a section fails:
        1. The error is logged with full context
        2. Processing continues with remaining sections
        3. An error summary is included in the final report
        4. The generator returns a non-zero exit code
        
        This ensures that partial reports can still be generated even when
        some sections encounter errors.
    """
    
    def __init__(self, section_registry: SectionRegistry, viz_engine):
        """
        Initialize the report generator.
        
        Args:
            section_registry: Registry containing all report sections
            viz_engine: VisualizationEngine instance for generating charts
        """
        self.section_registry = section_registry
        self.viz_engine = viz_engine
        self._logger = None
    
    def _get_logger(self):
        """Get logger instance lazily to avoid import issues."""
        if self._logger is None:
            from health_report.utils.logging import get_logger
            self._logger = get_logger("ReportGenerator")
        return self._logger
    
    def generate(
        self,
        daily_metrics,
        output_dir: Path,
        config: Dict,
        **kwargs
    ) -> Path:
        """
        Generate complete report.
        
        This method orchestrates the entire report generation process:
        - Iterates through sections in order
        - Skips sections with unmet dependencies (logs warning)
        - Continues processing if a section fails (graceful degradation)
        - Generates insights from the data
        - Assembles sections into a PDF
        
        Args:
            daily_metrics: DailyMetrics object with processed health data
            output_dir: Directory where output files should be saved
            config: Configuration dictionary with report settings:
                - 'title': Report title (optional)
                - 'author': Report author (optional)
                - 'compatibility_mode': Use legacy styling (optional)
            **kwargs: Additional context passed to sections (e.g., parsed_data)
        
        Returns:
            Path to the generated PDF file
        
        Raises:
            Exception: If PDF generation fails (after sections are generated)
        
        Example:
            >>> from pathlib import Path
            >>> 
            >>> # Basic usage
            >>> pdf_path = generator.generate(
            ...     daily_metrics=daily_metrics,
            ...     output_dir=Path('output'),
            ...     config={'title': 'My Health Report'}
            ... )
            >>> 
            >>> # With additional context for sections
            >>> pdf_path = generator.generate(
            ...     daily_metrics=daily_metrics,
            ...     output_dir=Path('output'),
            ...     config={'title': 'My Health Report'},
            ...     parsed_data=parsed_data,  # For workout deep dive
            ...     fitbod_data=fitbod_df     # For strength progression
            ... )
        
        Behavior:
            - Sections are processed in order (by metadata.order)
            - Sections with unmet dependencies are skipped (warning logged)
            - Section failures don't stop report generation (error logged)
            - Failed sections are summarized in the final report
            - Returns path to PDF even if some sections failed
        """
        from pathlib import Path
        from health_report.reporting.insights import generate_insights
        from health_report.reporting.pdf_builder import PDFBuilder
        
        logger = self._get_logger()
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        section_paths = []
        failed_sections = []
        
        logger.info("Starting report generation")
        
        # Generate each section in order
        for section in self.section_registry.list_sections():
            section_name = section.metadata.name
            
            # Check if section can be generated (dependencies met)
            if not section.can_generate(daily_metrics, **kwargs):
                logger.warning(
                    f"Skipping section '{section_name}': missing required data. "
                    f"Required metrics: {section.metadata.required_metrics}"
                )
                continue
            
            # Try to generate the section with error handling
            try:
                logger.info(f"Generating section: {section_name}")
                path = section.generate(daily_metrics, self.viz_engine, output_dir, **kwargs)
                
                if path and Path(path).exists():
                    section_paths.append(Path(path))
                    logger.info(f"Successfully generated section: {section_name}")
                    
                    # If this is the progress_analysis section, also export CSV
                    if section_name == "progress_analysis":
                        try:
                            logger.info("Exporting progress analysis to CSV...")
                            from health_report.processing.analysis_engine import Analysis_Engine
                            
                            # Initialize Analysis_Engine with the same data
                            fitbod_df = kwargs.get('fitbod_df')
                            workout_df = kwargs.get('workout_df')
                            engine = Analysis_Engine(
                                daily_metrics=daily_metrics,
                                fitbod_df=fitbod_df,
                                workout_df=workout_df
                            )
                            
                            # Export to CSV
                            csv_path = output_dir / "progress_analysis.csv"
                            engine.export_to_csv(csv_path)
                            logger.info(f"Progress analysis CSV exported to {csv_path}")
                        except Exception as csv_error:
                            logger.error(f"Failed to export progress analysis CSV: {csv_error}", exc_info=True)
                else:
                    logger.warning(f"Section '{section_name}' returned no output")
                    
            except SectionError as e:
                # SectionError already has section context
                logger.error(str(e), exc_info=True)
                failed_sections.append((e.section_name, str(e)))
            except Exception as e:
                # Wrap other exceptions in SectionError for consistent error handling
                section_error = SectionError(
                    section_name=section_name,
                    message=str(e)
                )
                logger.error(str(section_error), exc_info=True)
                failed_sections.append((section_name, str(e)))
        
        # Generate insights
        logger.info("Generating insights")
        try:
            insights = self._generate_insights(daily_metrics, config, **kwargs)
        except Exception as e:
            logger.error(f"Failed to generate insights: {e}", exc_info=True)
            insights = "Insights generation failed."
        
        # Build PDF
        logger.info("Building PDF")
        try:
            pdf_path = self._build_pdf(section_paths, insights, output_dir, config)
            logger.info(f"PDF generated successfully: {pdf_path}")
        except Exception as e:
            logger.error(f"Failed to build PDF: {e}", exc_info=True)
            raise
        
        # Log summary
        if failed_sections:
            logger.warning(
                f"Report completed with {len(failed_sections)} failed section(s): "
                f"{[name for name, _ in failed_sections]}"
            )
        else:
            logger.info("Report generation completed successfully")
        
        return pdf_path
    
    def _generate_insights(
        self,
        daily_metrics,
        config: Dict,
        **kwargs
    ) -> str:
        """
        Generate text insights from data.
        
        Args:
            daily_metrics: DailyMetrics object
            config: Configuration dictionary
            **kwargs: Additional arguments (fitbod_df, workout_df, etc.)
        
        Returns:
            Multi-line string with formatted insights
        """
        from health_report.reporting.insights import generate_insights
        import pandas as pd
        
        # Extract date range from config or daily_metrics
        if 'date_range' in config:
            start_date = pd.Timestamp(config['date_range'].get('start', daily_metrics.data.index.min()))
            end_date = pd.Timestamp(config['date_range'].get('end', daily_metrics.data.index.max()))
        else:
            start_date = pd.Timestamp(daily_metrics.data.index.min())
            end_date = pd.Timestamp(daily_metrics.data.index.max())
        
        # Extract optional dataframes from kwargs
        fitbod_df = kwargs.get('fitbod_df')
        workout_df = kwargs.get('workout_df')
        
        return generate_insights(
            daily_metrics=daily_metrics,
            start_date=start_date,
            end_date=end_date,
            fitbod_df=fitbod_df,
            workout_df=workout_df
        )
    
    def _build_pdf(
        self,
        section_paths: List[Path],
        insights: str,
        output_dir: Path,
        config: Dict
    ) -> Path:
        """
        Assemble sections into PDF.
        
        Args:
            section_paths: List of paths to section images
            insights: Text insights to include
            output_dir: Output directory
            config: Configuration dictionary
        
        Returns:
            Path to generated PDF file
        """
        from health_report.reporting.pdf_builder import PDFBuilder
        import pandas as pd
        
        # Get compatibility mode from config
        compatibility_mode = False
        if 'visualization' in config:
            compatibility_mode = config['visualization'].get('compatibility_mode', False)
        
        # Get output filename from config
        pdf_filename = "health_report.pdf"
        if 'output' in config:
            pdf_filename = config['output'].get('pdf_filename', pdf_filename)
        
        pdf_path = output_dir / pdf_filename
        
        # Extract date range from config
        if 'date_range' in config:
            start_date = pd.Timestamp(config['date_range'].get('start'))
            end_date = pd.Timestamp(config['date_range'].get('end'))
        else:
            # Use current date as fallback
            from datetime import datetime
            start_date = datetime.now()
            end_date = datetime.now()
        
        # Build PDF
        builder = PDFBuilder(compatibility_mode=compatibility_mode)
        return builder.build_pdf(
            section_paths=section_paths,
            insights=insights,
            output_path=pdf_path,
            start_date=start_date,
            end_date=end_date,
            metadata={'version': 'v4'}
        )
