"""In-memory session storage for parsed health data."""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Optional

import pandas as pd


@dataclass
class SessionData:
    """Parsed data for a single upload session."""

    daily_df: pd.DataFrame
    workout_df: pd.DataFrame
    fitbod_df: Optional[pd.DataFrame]
    start_date: str
    end_date: str
    created_at: datetime = field(default_factory=datetime.now)


# Global session store (single-user MVP — one active session)
_current_session: Optional[SessionData] = None


def store_session(
    daily_df: pd.DataFrame,
    workout_df: pd.DataFrame,
    fitbod_df: Optional[pd.DataFrame],
    start_date: str,
    end_date: str,
) -> str:
    """Store parsed data and return a session ID."""
    global _current_session
    session_id = str(uuid.uuid4())
    _current_session = SessionData(
        daily_df=daily_df,
        workout_df=workout_df,
        fitbod_df=fitbod_df,
        start_date=start_date,
        end_date=end_date,
    )
    return session_id


def get_session() -> Optional[SessionData]:
    """Get the current session data."""
    return _current_session


def clear_session():
    """Clear the current session."""
    global _current_session
    _current_session = None
