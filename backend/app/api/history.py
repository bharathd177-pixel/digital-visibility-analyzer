"""Audit history and dashboard stats."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.db_models import AuditJob, AuditResult
from app.models.schemas import AuditJobResponse, DashboardStats, HistoryResponse
from app.services import audit_service
from app.services.scoring import average

router = APIRouter(tags=["history"])


@router.get("/api/history", response_model=HistoryResponse)
def get_history(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> HistoryResponse:
    jobs, total = audit_service.list_jobs(db, limit=limit, offset=offset)
    payload = [AuditJobResponse(**audit_service.job_to_response_dict(j)) for j in jobs]
    return HistoryResponse(jobs=payload, total=total)


@router.get("/api/dashboard/stats", response_model=DashboardStats)
def dashboard_stats(db: Session = Depends(get_db)) -> DashboardStats:
    total_jobs = db.query(AuditJob).count()
    completed_jobs = db.query(AuditJob).filter(AuditJob.status == "completed").count()
    total_urls = db.query(AuditResult).filter(AuditResult.status == "completed").count()

    completed = db.query(AuditJob).filter(AuditJob.status == "completed").all()
    recent_raw, _ = audit_service.list_jobs(db, limit=5, offset=0)
    recent = [AuditJobResponse(**audit_service.job_to_response_dict(j)) for j in recent_raw]

    return DashboardStats(
        total_jobs=total_jobs,
        completed_jobs=completed_jobs,
        total_urls_audited=total_urls,
        average_overall_score=average([j.overall_score for j in completed]),
        average_seo_score=average([j.seo_score for j in completed]),
        average_aeo_score=average([j.aeo_score for j in completed]),
        average_geo_score=average([j.geo_score for j in completed]),
        recent_jobs=recent,
    )
