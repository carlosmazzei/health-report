"""Property-based tests for Strength_Analyzer component.

This module contains property-based tests using hypothesis to verify
correctness properties across all valid inputs for the Strength_Analyzer.

Properties tested:
- Property 2: Training Volume Calculation Correctness
- Property 3: Epley 1RM Formula Correctness
- Property 12: Progressive Overload Detection
- Property 13: Top Exercises Selection
- Property 14: Muscle Group Volume Aggregation
"""

import pandas as pd
import pytest
from hypothesis import given, strategies as st, assume, settings
from datetime import datetime, timedelta

from health_report.processing.analysis_engine import Strength_Analyzer


# ============================================================================
# Custom Strategies for Test Data Generation
# ============================================================================

@st.composite
def workout_set(draw):
    """Generate a valid workout set with reps and weight.
    
    Returns:
        tuple: (reps, weight) where reps is 1-30 and weight is 0-500 kg
    """
    reps = draw(st.integers(min_value=1, max_value=30))
    weight = draw(st.floats(min_value=0.0, max_value=500.0, allow_nan=False, allow_infinity=False))
    return reps, weight


@st.composite
def workout_set_with_sets(draw):
    """Generate a valid workout set with sets, reps, and weight.
    
    Returns:
        tuple: (sets, reps, weight)
    """
    sets = draw(st.integers(min_value=1, max_value=10))
    reps = draw(st.integers(min_value=1, max_value=30))
    weight = draw(st.floats(min_value=0.0, max_value=500.0, allow_nan=False, allow_infinity=False))
    return sets, reps, weight


@st.composite
def exercise_name(draw):
    """Generate a valid exercise name."""
    exercises = [
        'Barbell Squat', 'Bench Press', 'Deadlift', 'Overhead Press',
        'Barbell Row', 'Pull-ups', 'Dips', 'Leg Press', 'Lunges',
        'Romanian Deadlift', 'Incline Press', 'Lat Pulldown'
    ]
    return draw(st.sampled_from(exercises))


@st.composite
def muscle_group_name(draw):
    """Generate a valid muscle group name."""
    muscle_groups = [
        'Chest', 'Back', 'Shoulders', 'Quads', 'Hamstrings',
        'Glutes', 'Biceps', 'Triceps', 'Calves', 'Abs'
    ]
    return draw(st.sampled_from(muscle_groups))


@st.composite
def fitbod_dataframe(draw, min_rows=1, max_rows=100, include_sets=False, include_muscle_group=False):
    """Generate a valid Fitbod DataFrame.
    
    Args:
        draw: Hypothesis draw function
        min_rows: Minimum number of rows
        max_rows: Maximum number of rows
        include_sets: Whether to include 'sets' column
        include_muscle_group: Whether to include 'muscle_group' column
    
    Returns:
        pd.DataFrame with Fitbod exercise data
    """
    num_rows = draw(st.integers(min_value=min_rows, max_value=max_rows))
    
    # Generate dates (within a reasonable range)
    start_date = datetime(2024, 1, 1)
    dates = [start_date + timedelta(days=draw(st.integers(min_value=0, max_value=365))) 
             for _ in range(num_rows)]
    
    # Generate exercises
    exercises = [draw(exercise_name()) for _ in range(num_rows)]
    
    # Generate reps and weights
    reps = [draw(st.integers(min_value=1, max_value=30)) for _ in range(num_rows)]
    weights = [draw(st.floats(min_value=0.0, max_value=500.0, allow_nan=False, allow_infinity=False)) 
               for _ in range(num_rows)]
    
    data = {
        'date': pd.to_datetime(dates),
        'exercise': exercises,
        'reps': reps,
        'weight': weights
    }
    
    if include_sets:
        sets = [draw(st.integers(min_value=1, max_value=10)) for _ in range(num_rows)]
        data['sets'] = sets
    
    if include_muscle_group:
        muscle_groups = [draw(muscle_group_name()) for _ in range(num_rows)]
        data['muscle_group'] = muscle_groups
    
    return pd.DataFrame(data)


# ============================================================================
# Property 2: Training Volume Calculation Correctness
# **Validates: Requirements 3.1**
# ============================================================================

class TestTrainingVolumeProperty:
    """Property tests for training volume calculation."""
    
    @given(
        reps=st.integers(min_value=1, max_value=30),
        weight=st.floats(min_value=0.0, max_value=500.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100)
    def test_training_volume_without_sets_column(self, reps, weight):
        """Property 2: For any workout without sets column, volume = reps × weight.
        
        **Validates: Requirements 3.1**
        """
        # Create a single-row DataFrame (one set)
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15']),
            'exercise': ['Barbell Squat'],
            'reps': [reps],
            'weight': [weight]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_training_volume('Barbell Squat')
        
        # Expected volume: reps × weight (treating each row as 1 set)
        expected_volume = reps * weight
        
        assert len(volume) == 1, "Should have exactly one date entry"
        assert abs(volume.iloc[0] - expected_volume) < 0.001, \
            f"Volume should be {expected_volume}, got {volume.iloc[0]}"
    
    @given(
        sets=st.integers(min_value=1, max_value=10),
        reps=st.integers(min_value=1, max_value=30),
        weight=st.floats(min_value=0.0, max_value=500.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100)
    def test_training_volume_with_sets_column(self, sets, reps, weight):
        """Property 2: For any workout with sets column, volume = sets × reps × weight.
        
        **Validates: Requirements 3.1**
        """
        # Create a single-row DataFrame with sets column
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15']),
            'exercise': ['Barbell Squat'],
            'sets': [sets],
            'reps': [reps],
            'weight': [weight]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_training_volume('Barbell Squat')
        
        # Expected volume: sets × reps × weight
        expected_volume = sets * reps * weight
        
        assert len(volume) == 1, "Should have exactly one date entry"
        assert abs(volume.iloc[0] - expected_volume) < 0.001, \
            f"Volume should be {expected_volume}, got {volume.iloc[0]}"
    
    @given(
        workout_sets=st.lists(
            st.tuples(
                st.integers(min_value=1, max_value=30),  # reps
                st.floats(min_value=0.0, max_value=500.0, allow_nan=False, allow_infinity=False)  # weight
            ),
            min_size=1,
            max_size=10
        )
    )
    @settings(max_examples=100)
    def test_training_volume_aggregation_same_day(self, workout_sets):
        """Property 2: For multiple sets on same day, volume = sum of all set volumes.
        
        **Validates: Requirements 3.1**
        """
        # Create DataFrame with multiple sets on same day
        num_sets = len(workout_sets)
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15'] * num_sets),
            'exercise': ['Barbell Squat'] * num_sets,
            'reps': [reps for reps, _ in workout_sets],
            'weight': [weight for _, weight in workout_sets]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_training_volume('Barbell Squat')
        
        # Expected volume: sum of (reps × weight) for all sets
        expected_volume = sum(reps * weight for reps, weight in workout_sets)
        
        assert len(volume) == 1, "Should have exactly one date entry"
        assert abs(volume.iloc[0] - expected_volume) < 0.001, \
            f"Volume should be {expected_volume}, got {volume.iloc[0]}"


# ============================================================================
# Property 3: Epley 1RM Formula Correctness
# **Validates: Requirements 3.3**
# ============================================================================

class TestEpley1RMProperty:
    """Property tests for Epley 1RM formula."""
    
    @given(
        weight=st.floats(min_value=1.0, max_value=500.0, allow_nan=False, allow_infinity=False),
        reps=st.integers(min_value=0, max_value=30)
    )
    @settings(max_examples=100)
    def test_epley_formula_correctness(self, weight, reps):
        """Property 3: For any valid weight and reps, 1RM = weight × (1 + reps/30).
        
        **Validates: Requirements 3.3**
        """
        analyzer = Strength_Analyzer(
            fitbod_df=None,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        result = analyzer.estimate_1rm(weight=weight, reps=reps)
        
        # Expected: weight × (1 + reps/30)
        expected = weight * (1 + reps / 30)
        
        assert abs(result - expected) < 0.001, \
            f"1RM should be {expected}, got {result}"
    
    @given(
        weight=st.floats(min_value=1.0, max_value=500.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100)
    def test_epley_formula_single_rep(self, weight):
        """Property 3: For 1 rep, 1RM = weight × (1 + 1/30) = weight × 1.0333...
        
        **Validates: Requirements 3.3**
        """
        analyzer = Strength_Analyzer(
            fitbod_df=None,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        result = analyzer.estimate_1rm(weight=weight, reps=1)
        
        # Expected: weight × (1 + 1/30)
        expected = weight * (1 + 1/30)
        
        assert abs(result - expected) < 0.001, \
            f"1RM for 1 rep should be {expected}, got {result}"
    
    @given(
        weight=st.floats(min_value=1.0, max_value=500.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100)
    def test_epley_formula_zero_reps(self, weight):
        """Property 3: For 0 reps, 1RM = weight (no multiplier).
        
        **Validates: Requirements 3.3**
        """
        analyzer = Strength_Analyzer(
            fitbod_df=None,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        result = analyzer.estimate_1rm(weight=weight, reps=0)
        
        # Expected: weight × (1 + 0/30) = weight
        expected = weight
        
        assert abs(result - expected) < 0.001, \
            f"1RM for 0 reps should be {expected}, got {result}"
    
    @given(
        weight=st.floats(min_value=1.0, max_value=500.0, allow_nan=False, allow_infinity=False),
        reps=st.integers(min_value=1, max_value=30)
    )
    @settings(max_examples=100)
    def test_epley_formula_monotonicity(self, weight, reps):
        """Property 3: 1RM increases monotonically with reps for fixed weight.
        
        **Validates: Requirements 3.3**
        """
        analyzer = Strength_Analyzer(
            fitbod_df=None,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        result_current = analyzer.estimate_1rm(weight=weight, reps=reps)
        result_next = analyzer.estimate_1rm(weight=weight, reps=reps + 1)
        
        # 1RM should increase as reps increase
        assert result_next > result_current, \
            f"1RM should increase with more reps: {result_current} -> {result_next}"


# ============================================================================
# Property 12: Progressive Overload Detection
# **Validates: Requirements 3.2**
# ============================================================================

class TestProgressiveOverloadProperty:
    """Property tests for progressive overload detection."""
    
    @given(
        base_weight=st.floats(min_value=50.0, max_value=150.0, allow_nan=False, allow_infinity=False),
        percent_increase=st.floats(min_value=20.0, max_value=50.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=50, deadline=None)
    def test_progressive_overload_with_increasing_volume(self, base_weight, percent_increase):
        """Property 12: If volume increases by ≥10% with improving trend, detect overload.
        
        **Validates: Requirements 3.2**
        """
        # Create 90 days of data with increasing weight
        # The trend analyzer compares baseline (first 30 days) to current (last 30 days)
        # So we need to ensure the increase from baseline to current is >= 10%
        dates = pd.date_range('2024-01-01', periods=90, freq='D')
        
        # Calculate weights with linear increase
        # We want: (mean(days 60-90) - mean(days 1-30)) / mean(days 1-30) >= 10%
        # With linear increase, mean(days 1-30) ≈ weight at day 15
        # mean(days 60-90) ≈ weight at day 75
        # So we need weight[75] / weight[15] >= 1.1
        
        # Use a linear increase that ensures the percent_increase from start to end
        final_weight = base_weight * (1 + percent_increase / 100)
        increase_per_day = (final_weight - base_weight) / 89
        
        weights = [base_weight + i * increase_per_day for i in range(90)]
        
        fitbod_df = pd.DataFrame({
            'date': dates,
            'exercise': ['Barbell Squat'] * 90,
            'reps': [10] * 90,
            'weight': weights
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-03-30')
        )
        
        result = analyzer.detect_progressive_overload('Barbell Squat')
        
        # Should detect progressive overload (volume increasing by at least 20%)
        assert result == True, \
            f"Should detect progressive overload with {percent_increase}% increase"
    
    @given(
        weight=st.floats(min_value=50.0, max_value=200.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=50, deadline=None)
    def test_no_progressive_overload_with_constant_volume(self, weight):
        """Property 12: If volume is constant, do not detect overload.
        
        **Validates: Requirements 3.2**
        """
        # Create 90 days of data with constant weight
        dates = pd.date_range('2024-01-01', periods=90, freq='D')
        
        fitbod_df = pd.DataFrame({
            'date': dates,
            'exercise': ['Barbell Squat'] * 90,
            'reps': [10] * 90,
            'weight': [weight] * 90
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-03-30')
        )
        
        result = analyzer.detect_progressive_overload('Barbell Squat')
        
        # Should NOT detect progressive overload (no increase)
        assert result == False, \
            "Should not detect progressive overload with constant volume"
    
    @given(
        base_weight=st.floats(min_value=100.0, max_value=200.0, allow_nan=False, allow_infinity=False),
        decrease_rate=st.floats(min_value=0.1, max_value=0.5, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=50, deadline=None)
    def test_no_progressive_overload_with_decreasing_volume(self, base_weight, decrease_rate):
        """Property 12: If volume decreases, do not detect overload.
        
        **Validates: Requirements 3.2**
        """
        # Create 90 days of data with decreasing weight
        dates = pd.date_range('2024-01-01', periods=90, freq='D')
        
        # Ensure we don't go below 0
        weights = [max(base_weight - i * decrease_rate, 10.0) for i in range(90)]
        
        fitbod_df = pd.DataFrame({
            'date': dates,
            'exercise': ['Barbell Squat'] * 90,
            'reps': [10] * 90,
            'weight': weights
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-03-30')
        )
        
        result = analyzer.detect_progressive_overload('Barbell Squat')
        
        # Should NOT detect progressive overload (volume decreasing)
        assert result == False, \
            "Should not detect progressive overload with decreasing volume"


# ============================================================================
# Property 13: Top Exercises Selection
# **Validates: Requirements 3.4**
# ============================================================================

class TestTopExercisesProperty:
    """Property tests for top exercises selection."""
    
    @given(
        exercise_frequencies=st.lists(
            st.tuples(
                exercise_name(),
                st.integers(min_value=1, max_value=30)  # frequency (number of days)
            ),
            min_size=1,
            max_size=15,
            unique_by=lambda x: x[0]  # Unique exercise names
        ),
        top_n=st.integers(min_value=1, max_value=10)
    )
    @settings(max_examples=100)
    def test_top_exercises_sorted_by_frequency(self, exercise_frequencies, top_n):
        """Property 13: Top N exercises should be sorted by frequency (descending).
        
        **Validates: Requirements 3.4**
        """
        # Create DataFrame with exercises at specified frequencies
        rows = []
        for exercise, frequency in exercise_frequencies:
            for day in range(frequency):
                rows.append({
                    'date': pd.Timestamp('2024-01-01') + pd.Timedelta(days=day),
                    'exercise': exercise,
                    'reps': 10,
                    'weight': 100.0
                })
        
        fitbod_df = pd.DataFrame(rows)
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        result = analyzer.get_top_exercises_by_frequency(top_n=top_n)
        
        # Sort expected exercises by frequency (descending), then by name for determinism
        sorted_exercises = sorted(exercise_frequencies, key=lambda x: (-x[1], x[0]))
        expected_count = min(top_n, len(exercise_frequencies))
        expected_exercises = [ex for ex, _ in sorted_exercises[:expected_count]]
        
        # Result should have at most top_n exercises
        assert len(result) <= top_n, \
            f"Should return at most {top_n} exercises, got {len(result)}"
        
        # Result should have exactly min(top_n, total_exercises) exercises
        assert len(result) == expected_count, \
            f"Should return {expected_count} exercises, got {len(result)}"
        
        # Verify all returned exercises are in the expected set (order may vary for ties)
        # For exercises with unique frequencies, order should match
        result_set = set(result)
        expected_set = set(expected_exercises)
        assert result_set == expected_set, \
            f"Expected exercises {expected_set}, got {result_set}"
        
        # Verify that exercises are sorted by frequency (descending)
        # Get the frequencies of the returned exercises
        result_frequencies = []
        freq_map = {ex: freq for ex, freq in exercise_frequencies}
        for ex in result:
            result_frequencies.append(freq_map[ex])
        
        # Check that frequencies are in descending order
        for i in range(len(result_frequencies) - 1):
            assert result_frequencies[i] >= result_frequencies[i + 1], \
                f"Exercises should be sorted by frequency: {result} with frequencies {result_frequencies}"
    
    @given(
        num_exercises=st.integers(min_value=1, max_value=10),
        top_n=st.integers(min_value=1, max_value=20)
    )
    @settings(max_examples=100)
    def test_top_exercises_count_bounded(self, num_exercises, top_n):
        """Property 13: Number of returned exercises ≤ min(top_n, total_exercises).
        
        **Validates: Requirements 3.4**
        """
        # Create DataFrame with num_exercises unique exercises
        exercises = [f'Exercise_{i}' for i in range(num_exercises)]
        rows = []
        for i, exercise in enumerate(exercises):
            # Each exercise performed on (i+1) days for variety
            for day in range(i + 1):
                rows.append({
                    'date': pd.Timestamp('2024-01-01') + pd.Timedelta(days=day),
                    'exercise': exercise,
                    'reps': 10,
                    'weight': 100.0
                })
        
        fitbod_df = pd.DataFrame(rows)
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        result = analyzer.get_top_exercises_by_frequency(top_n=top_n)
        
        expected_count = min(top_n, num_exercises)
        
        assert len(result) == expected_count, \
            f"Should return {expected_count} exercises, got {len(result)}"


# ============================================================================
# Property 14: Muscle Group Volume Aggregation
# **Validates: Requirements 3.5**
# ============================================================================

class TestMuscleGroupVolumeProperty:
    """Property tests for muscle group volume aggregation."""
    
    @given(
        exercises_in_group=st.lists(
            st.tuples(
                st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll'))),  # exercise name
                st.integers(min_value=1, max_value=30),  # reps
                st.floats(min_value=0.0, max_value=500.0, allow_nan=False, allow_infinity=False)  # weight
            ),
            min_size=1,
            max_size=10
        )
    )
    @settings(max_examples=100)
    def test_muscle_group_volume_aggregation(self, exercises_in_group):
        """Property 14: Muscle group volume = sum of volumes for all exercises in group.
        
        **Validates: Requirements 3.5**
        """
        # Create DataFrame with multiple exercises in same muscle group
        num_exercises = len(exercises_in_group)
        fitbod_df = pd.DataFrame({
            'date': pd.to_datetime(['2024-01-15'] * num_exercises),
            'exercise': [f'Exercise_{i}' for i in range(num_exercises)],
            'muscle_group': ['Chest'] * num_exercises,
            'reps': [reps for _, reps, _ in exercises_in_group],
            'weight': [weight for _, _, weight in exercises_in_group]
        })
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_muscle_group_volume('Chest')
        
        # Expected volume: sum of (reps × weight) for all exercises
        expected_volume = sum(reps * weight for _, reps, weight in exercises_in_group)
        
        assert len(volume) == 1, "Should have exactly one date entry"
        assert abs(volume.iloc[0] - expected_volume) < 0.001, \
            f"Volume should be {expected_volume}, got {volume.iloc[0]}"
    
    @given(
        muscle_groups=st.lists(
            st.tuples(
                muscle_group_name(),
                st.integers(min_value=1, max_value=30),  # reps
                st.floats(min_value=0.0, max_value=500.0, allow_nan=False, allow_infinity=False)  # weight
            ),
            min_size=2,
            max_size=5,
            unique_by=lambda x: x[0]  # Unique muscle groups
        )
    )
    @settings(max_examples=100)
    def test_muscle_group_volume_isolation(self, muscle_groups):
        """Property 14: Each muscle group's volume is independent of others.
        
        **Validates: Requirements 3.5**
        """
        # Create DataFrame with exercises from different muscle groups
        rows = []
        for i, (muscle_group, reps, weight) in enumerate(muscle_groups):
            rows.append({
                'date': pd.Timestamp('2024-01-15'),
                'exercise': f'Exercise_{i}',
                'muscle_group': muscle_group,
                'reps': reps,
                'weight': weight
            })
        
        fitbod_df = pd.DataFrame(rows)
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        # Verify each muscle group's volume is calculated independently
        for muscle_group, reps, weight in muscle_groups:
            volume = analyzer.calculate_muscle_group_volume(muscle_group)
            expected_volume = reps * weight
            
            assert len(volume) == 1, f"Should have one entry for {muscle_group}"
            assert abs(volume.iloc[0] - expected_volume) < 0.001, \
                f"{muscle_group} volume should be {expected_volume}, got {volume.iloc[0]}"
    
    @given(
        exercises_per_day=st.lists(
            st.tuples(
                st.integers(min_value=0, max_value=30),  # day offset
                st.integers(min_value=1, max_value=30),  # reps
                st.floats(min_value=0.0, max_value=500.0, allow_nan=False, allow_infinity=False)  # weight
            ),
            min_size=1,
            max_size=20
        )
    )
    @settings(max_examples=100)
    def test_muscle_group_volume_daily_aggregation(self, exercises_per_day):
        """Property 14: Muscle group volume aggregates correctly across days.
        
        **Validates: Requirements 3.5**
        """
        # Create DataFrame with exercises on different days
        rows = []
        for day_offset, reps, weight in exercises_per_day:
            rows.append({
                'date': pd.Timestamp('2024-01-01') + pd.Timedelta(days=day_offset),
                'exercise': 'Bench Press',
                'muscle_group': 'Chest',
                'reps': reps,
                'weight': weight
            })
        
        fitbod_df = pd.DataFrame(rows)
        
        analyzer = Strength_Analyzer(
            fitbod_df=fitbod_df,
            start_date=pd.Timestamp('2024-01-01'),
            end_date=pd.Timestamp('2024-01-31')
        )
        
        volume = analyzer.calculate_muscle_group_volume('Chest')
        
        # Group expected volumes by day
        daily_volumes = {}
        for day_offset, reps, weight in exercises_per_day:
            date = pd.Timestamp('2024-01-01') + pd.Timedelta(days=day_offset)
            if date not in daily_volumes:
                daily_volumes[date] = 0
            daily_volumes[date] += reps * weight
        
        # Verify each day's volume
        assert len(volume) == len(daily_volumes), \
            f"Should have {len(daily_volumes)} days, got {len(volume)}"
        
        for date, expected_vol in daily_volumes.items():
            assert date in volume.index, f"Missing date {date} in result"
            assert abs(volume.loc[date] - expected_vol) < 0.001, \
                f"Volume for {date} should be {expected_vol}, got {volume.loc[date]}"
