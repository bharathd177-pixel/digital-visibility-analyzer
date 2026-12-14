"""Report download endpoints."""

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services import audit_service
from app.services.excel_service import generate_job_report

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/{job_id}/download")
def download_report(job_id: int, db: Session = Depends(get_db)) -> FileResponse:
    job = audit_service.get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Audit job not found.")
    if job.status not in {"completed", "failed"}:
        raise HTTPException(status_code=400, detail="Report is available after the job finishes.")

    path = Path(job.report_path) if job.report_path else None
    if not path or not path.exists():
        if not job.results:
            raise HTTPException(status_code=404, detail="No results available for report.")
        path = generate_job_report(db, job)

    return FileResponse(
        path=str(path),
        filename=path.name,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
