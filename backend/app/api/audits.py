"""Audit creation and status endpoints."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.models.db_models import AuditResult
from app.models.schemas import (
    AuditDetailResponse,
    AuditJobCreate,
    AuditJobResponse,
    AuditResultSummary,
    CheckResultSchema,
    EngineType,
)
from app.services import audit_service
from app.services.excel_service import extract_urls_from_excel

router = APIRouter(prefix="/api/audits", tags=["audits"])


@router.post("", response_model=AuditJobResponse)
def create_single_audit(payload: AuditJobCreate, db: Session = Depends(get_db)) -> AuditJobResponse:
    url = str(payload.url)
    job = audit_service.create_job(db, [url], payload.engine.value, source="single")
    audit_service.enqueue_job(job.id)
    job = audit_service.get_job(db, job.id)
    return AuditJobResponse(**audit_service.job_to_response_dict(job))


@router.post("/bulk", response_model=AuditJobResponse)
async def create_bulk_audit(
    engine: EngineType = Form(EngineType.complete),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> AuditJobResponse:
    if not file.filename or not file.filename.lower().endswith((".xlsx", ".xlsm", ".xltx", ".xltm")):
        raise HTTPException(status_code=400, detail="Upload an Excel file (.xlsx).")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    try:
        urls = extract_urls_from_excel(content)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Could not read Excel file: {exc}") from exc
    if not urls:
        raise HTTPException(status_code=400, detail="No valid URLs found in the first column.")
    if len(urls) > 200:
        raise HTTPException(status_code=400, detail="Maximum 200 URLs per bulk audit.")

    job = audit_service.create_job(db, urls, engine.value, source="bulk")
    audit_service.enqueue_job(job.id)
    job = audit_service.get_job(db, job.id)
    return AuditJobResponse(**audit_service.job_to_response_dict(job))


@router.get("/{job_id}", response_model=AuditJobResponse)
def get_audit_job(job_id: int, db: Session = Depends(get_db)) -> AuditJobResponse:
    job = audit_service.get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Audit job not found.")
    return AuditJobResponse(**audit_service.job_to_response_dict(job))


@router.get("/{job_id}/results/{result_id}", response_model=AuditDetailResponse)
def get_audit_result_detail(
    job_id: int, result_id: int, db: Session = Depends(get_db)
) -> AuditDetailResponse:
    result = (
        db.query(AuditResult)
        .options(joinedload(AuditResult.checks))
        .filter(AuditResult.id == result_id, AuditResult.job_id == job_id)
        .first()
    )
    if not result:
        raise HTTPException(status_code=404, detail="Audit result not found.")

    checks = [CheckResultSchema.model_validate(c) for c in result.checks]
    recommendations = [
        c.recommendation
        for c in result.checks
        if c.recommendation and c.status in {"failed", "warning"}
    ]
    return AuditDetailResponse(
        result=AuditResultSummary.model_validate(result),
        checks=checks,
        recommendations=recommendations,
    )
