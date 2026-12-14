"""Audit job orchestration: create jobs, run engines, persist results."""

from __future__ import annotations

import traceback
from concurrent.futures import ThreadPoolExecutor
from typing import Iterable

from sqlalchemy.orm import Session, joinedload

from app.database.session import SessionLocal
from app.engines import run_aeo_audit, run_geo_audit, run_seo_audit
from app.engines.base import CheckResult
from app.models.db_models import AuditCheck, AuditJob, AuditResult
from app.services.crawler import CrawlError, fetch_page
from app.services.excel_service import generate_job_report
from app.services.scoring import aggregate_engine_scores, average

_executor = ThreadPoolExecutor(max_workers=2)


def create_job(db: Session, urls: list[str], engine: str, source: str = "single") -> AuditJob:
    job = AuditJob(
        engine=engine,
        status="pending",
        source=source,
        total_urls=len(urls),
        completed_urls=0,
        failed_urls=0,
    )
    db.add(job)
    db.flush()
    for url in urls:
        db.add(AuditResult(job_id=job.id, url=url, status="pending"))
    db.commit()
    db.refresh(job)
    return job


def enqueue_job(job_id: int) -> None:
    _executor.submit(_run_job, job_id)


def get_job(db: Session, job_id: int) -> AuditJob | None:
    return (
        db.query(AuditJob)
        .options(joinedload(AuditJob.results).joinedload(AuditResult.checks))
        .filter(AuditJob.id == job_id)
        .first()
    )


def list_jobs(db: Session, limit: int = 50, offset: int = 0) -> tuple[list[AuditJob], int]:
    total = db.query(AuditJob).count()
    jobs = (
        db.query(AuditJob)
        .options(joinedload(AuditJob.results))
        .order_by(AuditJob.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return jobs, total


def _run_job(job_id: int) -> None:
    db = SessionLocal()
    try:
        job = db.query(AuditJob).filter(AuditJob.id == job_id).first()
        if not job:
            return
        job.status = "running"
        db.commit()

        results = db.query(AuditResult).filter(AuditResult.job_id == job_id).all()
        for result in results:
            _audit_single_result(db, job, result)

        job = db.query(AuditJob).options(joinedload(AuditJob.results)).filter(AuditJob.id == job_id).first()
        assert job is not None
        completed = [r for r in job.results if r.status == "completed"]
        failed = [r for r in job.results if r.status == "failed"]
        job.completed_urls = len(completed)
        job.failed_urls = len(failed)
        job.seo_score = average([r.seo_score for r in completed])
        job.aeo_score = average([r.aeo_score for r in completed])
        job.geo_score = average([r.geo_score for r in completed])
        job.overall_score = average([r.overall_score for r in completed])
        job.status = "completed" if completed else "failed"
        if not completed and failed:
            job.error_message = failed[0].error_message
        db.commit()

        # Reload with checks for report generation
        job = get_job(db, job_id)
        if job and job.status == "completed":
            generate_job_report(db, job)
    except Exception as exc:  # noqa: BLE001
        job = db.query(AuditJob).filter(AuditJob.id == job_id).first()
        if job:
            job.status = "failed"
            job.error_message = str(exc)
            db.commit()
    finally:
        db.close()


def _audit_single_result(db: Session, job: AuditJob, result: AuditResult) -> None:
    result.status = "running"
    db.commit()
    try:
        page = fetch_page(result.url)
        result.http_status = page["http_status"]
        result.final_url = page["final_url"]
        result.page_title = page.get("page_title")

        if page["http_status"] >= 400:
            result.status = "failed"
            result.error_message = f"HTTP {page['http_status']} while fetching URL"
            job.failed_urls += 1
            job.completed_urls = (job.completed_urls or 0) + 1
            db.commit()
            return

        checks = _run_engines(job.engine, page)
        for check in checks:
            db.add(
                AuditCheck(
                    result_id=result.id,
                    engine=check.engine,
                    check_id=check.check_id,
                    category=check.category,
                    name=check.name,
                    status=check.status.value,
                    message=check.message,
                    evidence=check.evidence,
                    recommendation=check.recommendation,
                )
            )

        scores = aggregate_engine_scores(checks)
        result.seo_score = scores["seo_score"]
        result.aeo_score = scores["aeo_score"]
        result.geo_score = scores["geo_score"]
        result.overall_score = scores["overall_score"]
        result.passed_count = scores["passed_count"]
        result.failed_count = scores["failed_count"]
        result.warning_count = scores["warning_count"]
        result.not_tested_count = scores["not_tested_count"]
        result.status = "completed"
        job.completed_urls = (job.completed_urls or 0) + 1
        db.commit()
    except CrawlError as exc:
        result.status = "failed"
        result.error_message = str(exc)
        job.failed_urls = (job.failed_urls or 0) + 1
        job.completed_urls = (job.completed_urls or 0) + 1
        db.commit()
    except Exception as exc:  # noqa: BLE001
        result.status = "failed"
        result.error_message = f"{exc}\n{traceback.format_exc()[:1000]}"
        job.failed_urls = (job.failed_urls or 0) + 1
        job.completed_urls = (job.completed_urls or 0) + 1
        db.commit()


def _run_engines(engine: str, page: dict) -> list[CheckResult]:
    checks: list[CheckResult] = []
    selected = engine.lower()
    if selected in ("seo", "complete"):
        # Fresh soup copies: engines may mutate soup (e.g. decompose)
        checks.extend(run_seo_audit(_clone_page(page)))
    if selected in ("aeo", "complete"):
        checks.extend(run_aeo_audit(_clone_page(page)))
    if selected in ("geo", "complete"):
        checks.extend(run_geo_audit(_clone_page(page)))
    return checks


def _clone_page(page: dict) -> dict:
    from bs4 import BeautifulSoup

    html = page.get("html") or ""
    return {
        **page,
        "soup": BeautifulSoup(html, "lxml"),
    }


def job_to_response_dict(job: AuditJob) -> dict:
    progress = 0.0
    if job.total_urls:
        progress = round((job.completed_urls / job.total_urls) * 100, 1)
    return {
        "id": job.id,
        "engine": job.engine,
        "status": job.status,
        "source": job.source,
        "total_urls": job.total_urls,
        "completed_urls": job.completed_urls,
        "failed_urls": job.failed_urls,
        "overall_score": job.overall_score,
        "seo_score": job.seo_score,
        "aeo_score": job.aeo_score,
        "geo_score": job.geo_score,
        "report_path": job.report_path,
        "error_message": job.error_message,
        "created_at": job.created_at,
        "updated_at": job.updated_at,
        "progress_percent": progress,
        "results": job.results or [],
    }
