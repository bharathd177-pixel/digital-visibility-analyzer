"""Excel import and export using openpyxl."""

from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.db_models import AuditJob


def extract_urls_from_excel(file_bytes: bytes) -> list[str]:
    """Read first-column URLs from the first sheet of an uploaded workbook."""
    wb = load_workbook(filename=BytesIO(file_bytes), read_only=True, data_only=True)
    ws = wb.active
    urls: list[str] = []
    seen: set[str] = set()
    for row in ws.iter_rows(values_only=True):
        if not row:
            continue
        value = row[0]
        if value is None:
            continue
        text = str(value).strip()
        if not text or text.lower() in {"url", "urls", "website", "link"}:
            continue
        if not text.startswith(("http://", "https://")):
            text = "https://" + text
        parsed = urlparse(text)
        if parsed.scheme in ("http", "https") and parsed.netloc and text not in seen:
            seen.add(text)
            urls.append(text)
    wb.close()
    return urls


def generate_job_report(db: Session, job: AuditJob) -> Path:
    """Create a consolidated Excel report for a job and return its path."""
    settings = get_settings()
    reports_dir = settings.reports_path
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"audit_job_{job.id}_{timestamp}.xlsx"
    path = reports_dir / filename

    wb = Workbook()
    summary = wb.active
    summary.title = "Summary"
    summary.append(["Digital Visibility Analyzer Report"])
    summary["A1"].font = Font(bold=True, size=14)
    summary.append([])
    summary.append(["Job ID", job.id])
    summary.append(["Engine", job.engine])
    summary.append(["Status", job.status])
    summary.append(["Source", job.source])
    summary.append(["Total URLs", job.total_urls])
    summary.append(["Completed URLs", job.completed_urls])
    summary.append(["Failed URLs", job.failed_urls])
    summary.append(["Overall Score", job.overall_score])
    summary.append(["SEO Score", job.seo_score])
    summary.append(["AEO Score", job.aeo_score])
    summary.append(["GEO Score", job.geo_score])
    summary.append(["Created At", job.created_at.isoformat() if job.created_at else ""])

    urls_sheet = wb.create_sheet("URL Results")
    urls_sheet.append(
        [
            "Result ID",
            "URL",
            "Status",
            "HTTP Status",
            "Page Title",
            "Overall",
            "SEO",
            "AEO",
            "GEO",
            "Passed",
            "Failed",
            "Warning",
            "Not Tested",
            "Error",
        ]
    )
    for result in job.results:
        urls_sheet.append(
            [
                result.id,
                result.url,
                result.status,
                result.http_status,
                result.page_title,
                result.overall_score,
                result.seo_score,
                result.aeo_score,
                result.geo_score,
                result.passed_count,
                result.failed_count,
                result.warning_count,
                result.not_tested_count,
                result.error_message,
            ]
        )

    checks_sheet = wb.create_sheet("Checks")
    checks_sheet.append(
        [
            "Result ID",
            "URL",
            "Engine",
            "Check ID",
            "Category",
            "Name",
            "Status",
            "Message",
            "Evidence",
            "Recommendation",
        ]
    )
    for result in job.results:
        for check in result.checks:
            checks_sheet.append(
                [
                    result.id,
                    result.url,
                    check.engine,
                    check.check_id,
                    check.category,
                    check.name,
                    check.status,
                    check.message,
                    check.evidence,
                    check.recommendation,
                ]
            )

    rec_sheet = wb.create_sheet("Recommendations")
    rec_sheet.append(["URL", "Engine", "Check", "Recommendation"])
    for result in job.results:
        for check in result.checks:
            if check.recommendation and check.status in {"failed", "warning", "not_tested"}:
                rec_sheet.append(
                    [result.url, check.engine, check.name, check.recommendation]
                )

    wb.save(path)
    job.report_path = str(path)
    db.add(job)
    db.commit()
    return path
