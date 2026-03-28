"""Pydantic response models for the API."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class UploadResponse(BaseModel):
    session_id: str
    date_range: Dict[str, str]
    metrics_available: List[str]
    row_count: int


class DateRangeResponse(BaseModel):
    start: str
    end: str


class MetricsSummary(BaseModel):
    metric: str
    current: Optional[float]
    previous: Optional[float]
    delta: Optional[float]
    delta_pct: Optional[float]
    avg: Optional[float]
    min_val: Optional[float]
    max_val: Optional[float]


class SummaryResponse(BaseModel):
    period: Dict[str, str]
    summaries: List[MetricsSummary]


class StrengthProgressionEntry(BaseModel):
    muscle_group: str
    week: str
    volume: float
    prev_volume: Optional[float]
    change_pct: Optional[float]
