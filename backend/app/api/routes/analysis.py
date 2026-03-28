"""Analysis routes – trends, recomp, correlations, summary."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.models.database import get_db
from backend.app.schemas.api import AnalysisSummary, CorrelationsResponse, RecompStatus, TrendOut
from backend.app.services.analysis_service import (
    analyze_correlations,
    analyze_recomp,
    analyze_trends,
    generate_summary,
)

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


@router.get("/trends", response_model=list[TrendOut])
def get_trends(
    dataset_id: int,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    return analyze_trends(db, dataset_id, start, end)


@router.get("/recomp", response_model=Optional[RecompStatus])
def get_recomp(
    dataset_id: int,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    bf_goal: Optional[float] = Query(None, description="Body fat % goal (decimal, e.g. 0.15)"),
    db: Session = Depends(get_db),
):
    return analyze_recomp(db, dataset_id, start, end, bf_goal)


@router.get("/correlations", response_model=CorrelationsResponse)
def get_correlations(
    dataset_id: int,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    return analyze_correlations(db, dataset_id, start, end)


@router.get("/summary", response_model=AnalysisSummary)
def get_summary(
    dataset_id: int,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    return generate_summary(db, dataset_id, start, end)
