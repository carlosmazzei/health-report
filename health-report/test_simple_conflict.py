"""Simple test to verify multi-source conflict resolution."""

from datetime import datetime
import pandas as pd

from health_report.parsers.base import ParsedRecord
from health_report.processing.processor import DataProcessor


def test_simple_conflict():
    """Test basic conflict resolution."""
    print("Starting test...")
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 1, 2)
    
    print("Creating source data...")
    # Source 1 (high priority) provides steps = 10000
    source1_data = {
        'records': [
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 10, 0),
                metric_name='steps',
                value=10000,
                unit='count'
            ),
        ],
        'sleep': [],
        'workouts': [],
    }
    
    # Source 2 (low priority) provides steps = 5000
    source2_data = {
        'records': [
            ParsedRecord(
                timestamp=datetime(2024, 1, 1, 10, 0),
                metric_name='steps',
                value=5000,
                unit='count'
            ),
        ],
        'sleep': [],
        'workouts': [],
    }
    
    sources = [
        {'name': 'high_priority', 'priority': 1, 'data': source1_data},
        {'name': 'low_priority', 'priority': 10, 'data': source2_data},
    ]
    
    print("Creating processor...")
    processor = DataProcessor(start_date, end_date)
    print("Processing multi-source...")
    result = processor.process_multi_source(sources)
    print("Processing complete!")
    
    # High priority source should win
    print(f"Result: {result.data.loc['2024-01-01', 'steps']}")
    assert result.data.loc['2024-01-01', 'steps'] == 10000
    print("Test passed!")


if __name__ == '__main__':
    test_simple_conflict()
