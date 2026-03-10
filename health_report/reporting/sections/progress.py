"""Progress Analysis section for health report.

This section generates a comprehensive fitness progress analysis showing:
- Overall progress score and ratings
- Fitness trends (VO2 max, RHR, HRV, HR recovery)
- Body composition changes (weight, body fat, lean mass)
- Strength progression (volume trends, 1RM estimates)
- Correlation matrix showing metric relationships
- Training load balance (ACWR)
- Time period comparisons
"""

from pathlib import Path
from typing import Optional
import pandas as pd

from health_report.processing.schema import DailyMetrics
from health_report.processing.analysis_engine import Analysis_Engine
from health_report.reporting.sections.base import ReportSection, SectionMetadata
from health_report.visualization.engine import VisualizationEngine
from health_report.utils.logging import get_logger

logger = get_logger("Section.Progress")


class ProgressReportSection(ReportSection):
    """Progress Analysis section showing comprehensive fitness progress."""
    
    @property
    def metadata(self) -> SectionMetadata:
        """Return section metadata."""
        return SectionMetadata(
            name="progress_analysis",
            title="Fitness Progress Analysis",
            order=11,
            required_metrics=["rhr", "hrv"],
            optional_metrics=[
                "vo2max",
                "hr_recovery",
                "weight_kg",
                "body_fat_pct",
                "lean_mass_kg",
                "muscle_mass_kg",
                "workout_load",
                "steps",
                "active_cal",
                "sleep_total_min",
                "sleep_efficiency",
                "wrist_temp_delta"
            ]
        )
    
    def can_generate(self, daily_metrics: DailyMetrics, **kwargs) -> bool:
        """
        Check if section can be generated with available data.
        
        Requires at least 50% completeness for required metrics (RHR, HRV)
        to ensure reliable trend analysis.
        
        Args:
            daily_metrics: The daily metrics data
            **kwargs: Additional context (unused)
            
        Returns:
            True if minimum data available for basic analysis, False otherwise
        """
        # Check that required metrics exist and have sufficient data
        for metric in self.metadata.required_metrics:
            series = daily_metrics.get_metric(metric)
            
            # Check if metric exists and has data
            if series.empty or series.isna().all():
                logger.warning(f"Cannot generate progress analysis: missing {metric}")
                return False
            
            # Check data completeness (≥50%)
            completeness = series.notna().sum() / len(series)
            if completeness < 0.5:
                logger.warning(
                    f"Cannot generate progress analysis: {metric} has insufficient data "
                    f"({completeness:.1%} completeness, need ≥50%)"
                )
                return False
        
        return True
    
    def generate(
        self,
        daily_metrics: DailyMetrics,
        viz_engine: VisualizationEngine,
        output_dir: Path,
        **kwargs
    ) -> Optional[Path]:
        """
        Generate progress analysis visualization.
        
        Initializes Analysis_Engine with input data, runs all analysis methods,
        and generates a multi-panel visualization. Handles missing data gracefully
        by performing partial analysis when complete data is unavailable.
        
        Args:
            daily_metrics: The daily metrics data
            viz_engine: The visualization engine to use
            output_dir: Directory to save output files
            **kwargs: Additional context (fitbod_df, workout_df if available)
            
        Returns:
            Path to generated PNG file, or None if insufficient data
        """
        logger.info("Generating progress analysis section")
        
        try:
            # Extract optional data sources from kwargs
            fitbod_df = kwargs.get('fitbod_df')
            workout_df = kwargs.get('workout_df')
            
            # Initialize Analysis_Engine
            logger.info("Initializing Analysis_Engine...")
            engine = Analysis_Engine(
                daily_metrics=daily_metrics,
                fitbod_df=fitbod_df,
                workout_df=workout_df
            )
            
            # Run all analysis methods
            logger.info("Running fitness trend analysis...")
            fitness_result = engine.analyze_fitness_trends()
            
            logger.info("Running body composition analysis...")
            body_comp_result = engine.analyze_body_composition()
            
            logger.info("Running strength progression analysis...")
            strength_result = engine.analyze_strength_progression()
            
            logger.info("Running correlation analysis...")
            correlation_result = engine.analyze_correlations()
            
            logger.info("Running training load analysis...")
            training_load_result = engine.analyze_training_load()
            
            logger.info("Comparing time periods...")
            period_comparison = engine.compare_time_periods(period_length='month')
            
            logger.info("Validating data quality...")
            data_quality = engine.validate_data_quality()
            
            logger.info("Generating progress summary...")
            progress_summary = engine.generate_progress_summary()
            
            # Check if we have minimum data for visualization
            if fitness_result is None and body_comp_result is None:
                logger.warning("Insufficient data for progress analysis visualization")
                return None
            
            # Generate multi-panel visualization
            logger.info("Creating multi-panel visualization...")
            output_path = output_dir / "progress_analysis.png"
            
            # Create figure with 7 panels in a grid layout
            import matplotlib.pyplot as plt
            fig = plt.figure(figsize=(11, 14))
            gs = fig.add_gridspec(4, 2, hspace=0.4, wspace=0.3)
            
            # Panel 1: Executive Summary (top, spans both columns)
            ax_summary = fig.add_subplot(gs[0, :])
            self._create_executive_summary_panel(ax_summary, progress_summary)
            
            # Panel 2: Fitness Trends (left column, row 2)
            ax_fitness = fig.add_subplot(gs[1, 0])
            self._create_fitness_trends_panel(ax_fitness, fitness_result)
            
            # Panel 3: Body Composition (right column, row 2)
            ax_body = fig.add_subplot(gs[1, 1])
            self._create_body_composition_panel(ax_body, body_comp_result, daily_metrics)
            
            # Panel 4: Strength Progression (left column, row 3)
            ax_strength = fig.add_subplot(gs[2, 0])
            self._create_strength_progression_panel(ax_strength, strength_result)
            
            # Panel 5: Correlation Matrix (right column, row 3)
            ax_corr = fig.add_subplot(gs[2, 1])
            self._create_correlation_matrix_panel(ax_corr, correlation_result)
            
            # Panel 6: Training Load (left column, row 4)
            ax_load = fig.add_subplot(gs[3, 0])
            self._create_training_load_panel(ax_load, training_load_result)
            
            # Panel 7: Time Comparison (right column, row 4)
            ax_time = fig.add_subplot(gs[3, 1])
            self._create_time_comparison_panel(ax_time, period_comparison)
            
            # Add main title
            fig.suptitle("Fitness Progress Analysis", fontsize=16, fontweight='bold', y=0.995)
            
            # Save figure
            fig.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close(fig)
            
            logger.info(f"Progress analysis visualization saved to {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Error generating progress analysis: {e}", exc_info=True)
            print(f"Error generating progress analysis: {e}")
            return None

    def _create_executive_summary_panel(self, ax, progress_summary: 'ProgressSummary') -> None:
        """Create executive summary panel showing overall progress.
        
        Displays:
        - Overall progress score (0-100)
        - Fitness, body comp, strength ratings
        - Most improved and needs attention metrics
        - Color coding: green=improving, red=declining, gray=stable
        
        Args:
            ax: Matplotlib axes to draw on
            progress_summary: Progress summary data
        """
        ax.axis('off')
        
        if progress_summary is None:
            ax.text(0.5, 0.5, 'Insufficient data for progress summary',
                   ha='center', va='center', fontsize=12, color='gray')
            return
        
        # Title
        ax.text(0.5, 0.95, 'Executive Summary', ha='center', va='top',
               fontsize=14, fontweight='bold')
        
        # Overall score with color coding
        score = progress_summary.overall_score
        score_color = self._get_trend_color('improving' if score >= 70 else 
                                           'declining' if score < 50 else 'stable')
        ax.text(0.5, 0.75, f'{score:.0f}', ha='center', va='center',
               fontsize=48, fontweight='bold', color=score_color)
        ax.text(0.5, 0.65, 'Overall Progress Score', ha='center', va='center',
               fontsize=10, color='gray')
        
        # Ratings in columns
        y_pos = 0.50
        ratings = [
            ('Fitness', progress_summary.fitness_rating),
            ('Body Comp', progress_summary.body_comp_rating),
            ('Strength', progress_summary.strength_rating)
        ]
        
        x_positions = [0.2, 0.5, 0.8]
        for x, (label, rating) in zip(x_positions, ratings):
            rating_color = self._get_rating_color(rating)
            ax.text(x, y_pos, label, ha='center', va='top',
                   fontsize=10, fontweight='bold')
            ax.text(x, y_pos - 0.08, rating.title(), ha='center', va='top',
                   fontsize=9, color=rating_color)
        
        # Most improved and needs attention
        y_pos = 0.25
        ax.text(0.25, y_pos, '↑ Most Improved', ha='center', va='top',
               fontsize=9, fontweight='bold', color='green')
        ax.text(0.25, y_pos - 0.08, progress_summary.most_improved_metric,
               ha='center', va='top', fontsize=8)
        
        ax.text(0.75, y_pos, '⚠ Needs Attention', ha='center', va='top',
               fontsize=9, fontweight='bold', color='red')
        ax.text(0.75, y_pos - 0.08, progress_summary.needs_attention_metric,
               ha='center', va='top', fontsize=8)
    
    def _create_fitness_trends_panel(self, ax, fitness_result: 'FitnessTrendResult') -> None:
        """Create fitness trends panel with time series plots.
        
        Displays:
        - VO2 max, RHR, HRV, HR recovery time series
        - Trend lines with confidence intervals
        - Rate of change annotations
        - Highlights for significant improvements (≥5%)
        
        Args:
            ax: Matplotlib axes to draw on
            fitness_result: Fitness trend analysis results
        """
        if fitness_result is None:
            ax.text(0.5, 0.5, 'Insufficient data for fitness trends',
                   ha='center', va='center', fontsize=10, color='gray',
                   transform=ax.transAxes)
            ax.set_title('Fitness Trends', fontsize=12, fontweight='bold')
            ax.axis('off')
            return
        
        ax.set_title('Fitness Trends', fontsize=12, fontweight='bold')
        
        # Display composite score and trend
        composite = fitness_result.composite_trend
        trend_color = self._get_trend_color(composite.direction)
        
        # Create text summary
        y_pos = 0.9
        ax.text(0.5, y_pos, f'Composite Fitness Score: {fitness_result.composite_score:.1f}',
               ha='center', va='top', fontsize=11, fontweight='bold',
               transform=ax.transAxes)
        
        y_pos -= 0.15
        ax.text(0.5, y_pos, f'{composite.direction.title()} ({composite.percent_change:+.1f}%)',
               ha='center', va='top', fontsize=10, color=trend_color,
               transform=ax.transAxes)
        
        # List individual metrics with trends
        y_pos -= 0.15
        metrics = [
            ('VO2 Max', fitness_result.vo2max_trend),
            ('RHR', fitness_result.rhr_trend),
            ('HRV', fitness_result.hrv_trend),
            ('HR Recovery', fitness_result.hr_recovery_trend)
        ]
        
        for label, trend in metrics:
            if trend is None:
                continue
            
            color = self._get_trend_color(trend.direction)
            is_significant = trend.metric_name in fitness_result.significant_improvements
            marker = '★ ' if is_significant else ''
            
            ax.text(0.1, y_pos, f'{marker}{label}:', ha='left', va='top',
                   fontsize=9, transform=ax.transAxes)
            ax.text(0.9, y_pos, f'{trend.percent_change:+.1f}%',
                   ha='right', va='top', fontsize=9, color=color,
                   transform=ax.transAxes)
            
            y_pos -= 0.12
        
        # Legend for significant improvements
        if fitness_result.significant_improvements:
            ax.text(0.5, 0.05, '★ = Significant improvement (≥5%)',
                   ha='center', va='bottom', fontsize=7, color='gray',
                   transform=ax.transAxes)
        
        ax.axis('off')
    
    def _create_body_composition_panel(self, ax, body_comp_result: 'BodyCompResult',
                                      daily_metrics: DailyMetrics) -> None:
        """Create body composition panel with trends.
        
        Displays:
        - Weight, body fat %, lean mass with 7-day rolling averages
        - Trend lines
        - Recomposition pattern highlighting
        - Segmental muscle distribution if available
        
        Args:
            ax: Matplotlib axes to draw on
            body_comp_result: Body composition analysis results
            daily_metrics: Daily metrics for checking segmental data
        """
        if body_comp_result is None:
            ax.text(0.5, 0.5, 'Insufficient data for body composition',
                   ha='center', va='center', fontsize=10, color='gray',
                   transform=ax.transAxes)
            ax.set_title('Body Composition', fontsize=12, fontweight='bold')
            ax.axis('off')
            return
        
        ax.set_title('Body Composition', fontsize=12, fontweight='bold')
        
        # Display recomposition status
        y_pos = 0.9
        if body_comp_result.is_recomposition:
            ax.text(0.5, y_pos, '✓ Optimal Body Recomposition',
                   ha='center', va='top', fontsize=11, fontweight='bold',
                   color='green', transform=ax.transAxes)
        else:
            ax.text(0.5, y_pos, 'Body Composition Changes',
                   ha='center', va='top', fontsize=11, fontweight='bold',
                   transform=ax.transAxes)
        
        # Display lean mass ratio
        y_pos -= 0.15
        ratio = body_comp_result.lean_mass_ratio
        if not pd.isna(ratio) and abs(ratio) < 100:  # Sanity check
            ax.text(0.5, y_pos, f'Lean Mass Ratio: {ratio:.1%}',
                   ha='center', va='top', fontsize=9, color='gray',
                   transform=ax.transAxes)
            y_pos -= 0.12
        
        # List metrics with trends
        metrics = [
            ('Weight', body_comp_result.weight_trend),
            ('Body Fat %', body_comp_result.body_fat_pct_trend),
            ('Lean Mass', body_comp_result.lean_mass_trend),
            ('Muscle Mass', body_comp_result.muscle_mass_trend)
        ]
        
        for label, trend in metrics:
            if trend is None:
                continue
            
            color = self._get_trend_color(trend.direction)
            
            ax.text(0.1, y_pos, f'{label}:', ha='left', va='top',
                   fontsize=9, transform=ax.transAxes)
            ax.text(0.9, y_pos, f'{trend.percent_change:+.1f}%',
                   ha='right', va='top', fontsize=9, color=color,
                   transform=ax.transAxes)
            
            y_pos -= 0.12
        
        # Segmental muscle distribution if available
        if body_comp_result.segmental_trends:
            y_pos -= 0.05
            ax.text(0.5, y_pos, 'Segmental Muscle Distribution',
                   ha='center', va='top', fontsize=9, fontweight='bold',
                   transform=ax.transAxes)
            y_pos -= 0.12
            
            for segment, trend in body_comp_result.segmental_trends.items():
                color = self._get_trend_color(trend.direction)
                segment_label = segment.replace('seg_muscle_', '').replace('_', ' ').title()
                
                ax.text(0.1, y_pos, f'{segment_label}:', ha='left', va='top',
                       fontsize=8, transform=ax.transAxes)
                ax.text(0.9, y_pos, f'{trend.percent_change:+.1f}%',
                       ha='right', va='top', fontsize=8, color=color,
                       transform=ax.transAxes)
                
                y_pos -= 0.10
        
        ax.axis('off')
    
    def _create_strength_progression_panel(self, ax, strength_result: 'StrengthResult') -> None:
        """Create strength progression panel.
        
        Displays:
        - Volume trends for top 5 exercises
        - 1RM estimates
        - Exercises with ≥10% volume increase highlighted
        - Muscle group progression summary
        
        Args:
            ax: Matplotlib axes to draw on
            strength_result: Strength progression analysis results
        """
        if strength_result is None or not strength_result.top_exercises:
            ax.text(0.5, 0.5, 'Insufficient data for strength progression',
                   ha='center', va='center', fontsize=10, color='gray',
                   transform=ax.transAxes)
            ax.set_title('Strength Progression', fontsize=12, fontweight='bold')
            ax.axis('off')
            return
        
        ax.set_title('Strength Progression', fontsize=12, fontweight='bold')
        
        # Display strongest muscle group
        y_pos = 0.9
        ax.text(0.5, y_pos, f'Strongest: {strength_result.strongest_progression}',
               ha='center', va='top', fontsize=11, fontweight='bold',
               color='green', transform=ax.transAxes)
        
        # Top 5 exercises
        y_pos -= 0.15
        ax.text(0.5, y_pos, 'Top 5 Exercises',
               ha='center', va='top', fontsize=10, fontweight='bold',
               transform=ax.transAxes)
        
        y_pos -= 0.12
        for exercise in strength_result.top_exercises[:5]:
            color = self._get_trend_color(exercise.volume_trend.direction)
            marker = '★ ' if exercise.has_progressive_overload else ''
            
            # Exercise name (truncate if too long)
            name = exercise.exercise_name[:20] + '...' if len(exercise.exercise_name) > 20 else exercise.exercise_name
            
            ax.text(0.1, y_pos, f'{marker}{name}', ha='left', va='top',
                   fontsize=8, transform=ax.transAxes)
            ax.text(0.9, y_pos, f'{exercise.volume_increase_pct:+.0f}%',
                   ha='right', va='top', fontsize=8, color=color,
                   transform=ax.transAxes)
            
            y_pos -= 0.10
        
        # Legend
        ax.text(0.5, 0.05, '★ = Progressive overload (≥10% increase)',
               ha='center', va='bottom', fontsize=7, color='gray',
               transform=ax.transAxes)
        
        ax.axis('off')
    
    def _create_correlation_matrix_panel(self, ax, correlation_result: 'CorrelationResult') -> None:
        """Create correlation matrix heatmap.
        
        Displays:
        - Heatmap of correlation coefficients
        - Color coding for correlation strength
        - Annotations for significant correlations (p < 0.05)
        
        Args:
            ax: Matplotlib axes to draw on
            correlation_result: Correlation analysis results
        """
        if correlation_result is None or correlation_result.correlation_matrix.empty:
            ax.text(0.5, 0.5, 'Insufficient data for correlations',
                   ha='center', va='center', fontsize=10, color='gray',
                   transform=ax.transAxes)
            ax.set_title('Correlation Matrix', fontsize=12, fontweight='bold')
            ax.axis('off')
            return
        
        ax.set_title('Correlation Matrix', fontsize=12, fontweight='bold')
        
        # Display top fitness factors
        y_pos = 0.9
        ax.text(0.5, y_pos, 'Top Fitness Factors',
               ha='center', va='top', fontsize=10, fontweight='bold',
               transform=ax.transAxes)
        
        y_pos -= 0.12
        for i, pair in enumerate(correlation_result.top_fitness_factors[:3], 1):
            # Determine color based on correlation strength
            if abs(pair.correlation) > 0.7:
                color = 'darkgreen' if pair.correlation > 0 else 'darkred'
            elif abs(pair.correlation) > 0.4:
                color = 'green' if pair.correlation > 0 else 'red'
            else:
                color = 'gray'
            
            marker = '*' if pair.is_significant else ''
            
            ax.text(0.1, y_pos, f'{i}. {pair.metric2}{marker}', ha='left', va='top',
                   fontsize=9, transform=ax.transAxes)
            ax.text(0.9, y_pos, f'r={pair.correlation:.2f}',
                   ha='right', va='top', fontsize=9, color=color,
                   transform=ax.transAxes)
            
            y_pos -= 0.10
        
        # Display key insights
        if correlation_result.insights:
            y_pos -= 0.05
            ax.text(0.5, y_pos, 'Key Insights',
                   ha='center', va='top', fontsize=10, fontweight='bold',
                   transform=ax.transAxes)
            
            y_pos -= 0.12
            for insight in correlation_result.insights[:3]:  # Show top 3 insights
                # Wrap text if too long
                if len(insight) > 50:
                    insight = insight[:47] + '...'
                
                ax.text(0.5, y_pos, insight, ha='center', va='top',
                       fontsize=7, wrap=True, transform=ax.transAxes)
                y_pos -= 0.10
        
        # Legend
        ax.text(0.5, 0.05, '* = Statistically significant (p < 0.05)',
               ha='center', va='bottom', fontsize=7, color='gray',
               transform=ax.transAxes)
        
        ax.axis('off')
    
    def _create_training_load_panel(self, ax, training_load_result: 'TrainingLoadResult') -> None:
        """Create training load panel with ACWR.
        
        Displays:
        - ACWR over time
        - Zone shading (undertraining/optimal/injury risk)
        - Periods exceeding safe thresholds highlighted
        
        Args:
            ax: Matplotlib axes to draw on
            training_load_result: Training load analysis results
        """
        if training_load_result is None:
            ax.text(0.5, 0.5, 'Insufficient data for training load',
                   ha='center', va='center', fontsize=10, color='gray',
                   transform=ax.transAxes)
            ax.set_title('Training Load (ACWR)', fontsize=12, fontweight='bold')
            ax.axis('off')
            return
        
        ax.set_title('Training Load (ACWR)', fontsize=12, fontweight='bold')
        
        # Display load balance rating
        y_pos = 0.9
        rating_color = self._get_rating_color(training_load_result.load_balance_rating)
        ax.text(0.5, y_pos, f'Load Balance: {training_load_result.load_balance_rating.title()}',
               ha='center', va='top', fontsize=11, fontweight='bold',
               color=rating_color, transform=ax.transAxes)
        
        # Zone distribution
        y_pos -= 0.15
        total_days = (training_load_result.optimal_days + 
                     training_load_result.undertraining_days + 
                     training_load_result.injury_risk_days)
        
        if total_days > 0:
            zones = [
                ('Optimal (0.8-1.3)', training_load_result.optimal_days, 'green'),
                ('Undertraining (<0.8)', training_load_result.undertraining_days, 'gray'),
                ('Injury Risk (>1.5)', training_load_result.injury_risk_days, 'red')
            ]
            
            for label, days, color in zones:
                pct = (days / total_days) * 100
                ax.text(0.1, y_pos, label, ha='left', va='top',
                       fontsize=9, transform=ax.transAxes)
                ax.text(0.9, y_pos, f'{days} days ({pct:.0f}%)',
                       ha='right', va='top', fontsize=9, color=color,
                       transform=ax.transAxes)
                y_pos -= 0.12
        
        # Average recovery time
        y_pos -= 0.05
        if training_load_result.avg_recovery_time > 0:
            ax.text(0.5, y_pos, f'Avg Recovery Time: {training_load_result.avg_recovery_time:.1f} hours',
                   ha='center', va='top', fontsize=9, color='gray',
                   transform=ax.transAxes)
        
        ax.axis('off')
    
    def _create_time_comparison_panel(self, ax, period_comparison: 'PeriodComparison') -> None:
        """Create time period comparison panel.
        
        Displays:
        - Side-by-side comparison of time periods
        - Percentage changes between periods
        - Consistent improvements highlighted
        - Baseline vs. recent comparison
        
        Args:
            ax: Matplotlib axes to draw on
            period_comparison: Time period comparison results
        """
        if period_comparison is None or not period_comparison.periods:
            ax.text(0.5, 0.5, 'Insufficient data for time comparison',
                   ha='center', va='center', fontsize=10, color='gray',
                   transform=ax.transAxes)
            ax.set_title('Time Period Comparison', fontsize=12, fontweight='bold')
            ax.axis('off')
            return
        
        ax.set_title('Time Period Comparison', fontsize=12, fontweight='bold')
        
        # Display baseline comparison
        y_pos = 0.9
        ax.text(0.5, y_pos, 'Recent vs. Baseline',
               ha='center', va='top', fontsize=10, fontweight='bold',
               transform=ax.transAxes)
        
        y_pos -= 0.12
        # Show top 5 metrics with biggest changes
        sorted_metrics = sorted(period_comparison.baseline_comparison.items(),
                               key=lambda x: abs(x[1]), reverse=True)
        
        for metric, change in sorted_metrics[:5]:
            color = 'green' if change > 0 else 'red' if change < 0 else 'gray'
            marker = '✓ ' if metric in period_comparison.consistent_improvements else ''
            
            # Format metric name
            metric_label = metric.replace('_', ' ').title()[:20]
            
            ax.text(0.1, y_pos, f'{marker}{metric_label}', ha='left', va='top',
                   fontsize=9, transform=ax.transAxes)
            ax.text(0.9, y_pos, f'{change:+.1f}%',
                   ha='right', va='top', fontsize=9, color=color,
                   transform=ax.transAxes)
            
            y_pos -= 0.10
        
        # Consistent improvements summary
        if period_comparison.consistent_improvements:
            y_pos -= 0.05
            count = len(period_comparison.consistent_improvements)
            ax.text(0.5, y_pos, f'{count} metrics with consistent improvement',
                   ha='center', va='top', fontsize=8, color='green',
                   transform=ax.transAxes)
        
        # Legend
        ax.text(0.5, 0.05, '✓ = Consistent improvement across all periods',
               ha='center', va='bottom', fontsize=7, color='gray',
               transform=ax.transAxes)
        
        ax.axis('off')
    
    def _get_trend_color(self, direction: str) -> str:
        """Get color for trend direction.
        
        Args:
            direction: Trend direction ('improving', 'declining', 'stable')
            
        Returns:
            Color string (green, red, or gray)
        """
        if direction == 'improving':
            return 'green'
        elif direction == 'declining':
            return 'red'
        else:
            return 'gray'
    
    def _get_rating_color(self, rating: str) -> str:
        """Get color for progress rating.
        
        Args:
            rating: Rating string (excellent, good, moderate, minimal, declining, needs_improvement)
            
        Returns:
            Color string
        """
        rating_lower = rating.lower()
        if rating_lower in ['excellent', 'good']:
            return 'green'
        elif rating_lower in ['moderate']:
            return 'orange'
        elif rating_lower in ['minimal', 'needs_improvement']:
            return 'gray'
        else:  # declining
            return 'red'
