"""Unit tests for Correlation_Analyzer component.

Tests the correlation analysis functionality including:
- Pearson correlation coefficient calculation
- P-value computation
- Handling of missing data
- Edge cases (insufficient data, single metric, etc.)
"""

import pytest
import pandas as pd
import numpy as np
from scipy.stats import pearsonr

from health_report.processing.analysis_engine import Correlation_Analyzer


class TestCorrelationAnalyzer:
    """Test suite for Correlation_Analyzer."""
    
    def test_compute_correlations_basic(self):
        """Test basic correlation computation with two metrics."""
        # Create simple test data with known correlation
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame({
            'metric1': range(30),  # Linear increase
            'metric2': range(0, 60, 2),  # Perfect positive correlation
        }, index=dates)
        
        analyzer = Correlation_Analyzer(data)
        corr_matrix = analyzer.compute_correlations()
        
        # Check shape
        assert corr_matrix.shape == (2, 2)
        
        # Check diagonal is 1.0 (self-correlation)
        assert corr_matrix.loc['metric1', 'metric1'] == pytest.approx(1.0)
        assert corr_matrix.loc['metric2', 'metric2'] == pytest.approx(1.0)
        
        # Check perfect positive correlation
        assert corr_matrix.loc['metric1', 'metric2'] == pytest.approx(1.0, abs=0.001)
        assert corr_matrix.loc['metric2', 'metric1'] == pytest.approx(1.0, abs=0.001)
    
    def test_compute_correlations_negative(self):
        """Test correlation with negative relationship."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame({
            'metric1': range(30),
            'metric2': range(29, -1, -1),  # Perfect negative correlation
        }, index=dates)
        
        analyzer = Correlation_Analyzer(data)
        corr_matrix = analyzer.compute_correlations()
        
        # Check perfect negative correlation
        assert corr_matrix.loc['metric1', 'metric2'] == pytest.approx(-1.0, abs=0.001)
    
    def test_compute_correlations_with_missing_data(self):
        """Test correlation computation handles missing data."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame({
            'metric1': range(30),
            'metric2': [i if i % 3 != 0 else np.nan for i in range(30)],
        }, index=dates)
        
        analyzer = Correlation_Analyzer(data)
        corr_matrix = analyzer.compute_correlations()
        
        # Should still compute correlation on available pairs
        assert corr_matrix.shape == (2, 2)
        assert not pd.isna(corr_matrix.loc['metric1', 'metric2'])
    
    def test_compute_correlations_insufficient_data(self):
        """Test correlation returns empty DataFrame with insufficient data."""
        dates = pd.date_range('2024-01-01', periods=1, freq='D')
        data = pd.DataFrame({
            'metric1': [1],
            'metric2': [2],
        }, index=dates)
        
        analyzer = Correlation_Analyzer(data)
        corr_matrix = analyzer.compute_correlations()
        
        # Should return empty DataFrame (need at least 2 points)
        assert corr_matrix.empty
    
    def test_compute_correlations_single_metric(self):
        """Test correlation with only one metric returns empty DataFrame."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame({
            'metric1': range(30),
        }, index=dates)
        
        analyzer = Correlation_Analyzer(data)
        corr_matrix = analyzer.compute_correlations()
        
        # Should return empty DataFrame (need at least 2 metrics)
        assert corr_matrix.empty
    
    def test_compute_correlations_specific_metrics(self):
        """Test correlation computation with specific metric selection."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame({
            'metric1': range(30),
            'metric2': range(0, 60, 2),
            'metric3': range(0, 90, 3),
        }, index=dates)
        
        analyzer = Correlation_Analyzer(data)
        corr_matrix = analyzer.compute_correlations(metrics=['metric1', 'metric2'])
        
        # Should only include requested metrics
        assert corr_matrix.shape == (2, 2)
        assert 'metric1' in corr_matrix.index
        assert 'metric2' in corr_matrix.index
        assert 'metric3' not in corr_matrix.index
    
    def test_compute_p_values_basic(self):
        """Test p-value computation for correlations."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        data = pd.DataFrame({
            'metric1': range(30),
            'metric2': range(0, 60, 2),  # Perfect correlation
        }, index=dates)
        
        analyzer = Correlation_Analyzer(data)
        p_values = analyzer.compute_p_values()
        
        # Check shape
        assert p_values.shape == (2, 2)
        
        # Check diagonal is 1.0 (self-correlation p-value)
        assert p_values.loc['metric1', 'metric1'] == pytest.approx(1.0)
        assert p_values.loc['metric2', 'metric2'] == pytest.approx(1.0)
        
        # Perfect correlation should have very small p-value
        assert p_values.loc['metric1', 'metric2'] < 0.001
        assert p_values.loc['metric2', 'metric1'] < 0.001
    
    def test_compute_p_values_matches_scipy(self):
        """Test that p-values match scipy.stats.pearsonr."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        np.random.seed(42)
        data = pd.DataFrame({
            'metric1': np.random.randn(30),
            'metric2': np.random.randn(30),
        }, index=dates)
        
        analyzer = Correlation_Analyzer(data)
        p_values = analyzer.compute_p_values()
        
        # Compute expected p-value using scipy
        _, expected_p = pearsonr(data['metric1'], data['metric2'])
        
        # Check our p-value matches scipy
        assert p_values.loc['metric1', 'metric2'] == pytest.approx(expected_p, abs=0.0001)
    
    def test_compute_p_values_insufficient_data(self):
        """Test p-value computation with insufficient data."""
        dates = pd.date_range('2024-01-01', periods=1, freq='D')
        data = pd.DataFrame({
            'metric1': [1],
            'metric2': [2],
        }, index=dates)
        
        analyzer = Correlation_Analyzer(data)
        p_values = analyzer.compute_p_values()
        
        # Should return empty DataFrame
        assert p_values.empty
    
    def test_correlation_coefficient_range(self):
        """Test that correlation coefficients are always in [-1, 1]."""
        dates = pd.date_range('2024-01-01', periods=50, freq='D')
        np.random.seed(123)
        data = pd.DataFrame({
            'metric1': np.random.randn(50),
            'metric2': np.random.randn(50),
            'metric3': np.random.randn(50),
        }, index=dates)
        
        analyzer = Correlation_Analyzer(data)
        corr_matrix = analyzer.compute_correlations()
        
        # All correlations should be in [-1, 1]
        assert (corr_matrix >= -1.0).all().all()
        assert (corr_matrix <= 1.0).all().all()
    
    def test_correlation_matrix_symmetry(self):
        """Test that correlation matrix is symmetric."""
        dates = pd.date_range('2024-01-01', periods=30, freq='D')
        np.random.seed(456)
        data = pd.DataFrame({
            'metric1': np.random.randn(30),
            'metric2': np.random.randn(30),
            'metric3': np.random.randn(30),
        }, index=dates)
        
        analyzer = Correlation_Analyzer(data)
        corr_matrix = analyzer.compute_correlations()
        
        # Matrix should be symmetric
        for i in corr_matrix.index:
            for j in corr_matrix.columns:
                assert corr_matrix.loc[i, j] == pytest.approx(corr_matrix.loc[j, i])
