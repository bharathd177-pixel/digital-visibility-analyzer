"""Pydantic request/response schemas."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, HttpUrl


class EngineType(str, Enum):
    seo = "seo"
    aeo = "aeo"
    geo = "geo"
    complete = "complete"


class AuditJobCreate(BaseModel):
    url: HttpUrl
    engine: EngineType = EngineType.complete


class CheckResultSchema(BaseModel):
    engine: str
    check_id: str
    category: str
    name: str
    status: str
    message: str
    evidence: Optional[str] = None
    recommendation: Optional[str] = None

    model_config = {"from_attributes": True}


class AuditResultSummary(BaseModel):
    id: int
    url: str
    status: str
    http_status: Optional[int] = None
    final_url: Optional[str] = None
    page_title: Optional[str] = None
    overall_score: Optional[float] = None
    seo_score: Optional[float] = None
    aeo_score: Optional[float] = None
    geo_score: Optional[float] = None
    passed_count: int = 0
    failed_count: int = 0
    warning_count: int = 0
    not_tested_count: int = 0
    error_message: Optional[str] = None

    model_config = {"from_attributes": True}


class AuditJobResponse(BaseModel):
    id: int
    engine: str
    status: str
    source: str
    total_urls: int
    completed_urls: int
    failed_urls: int
    overall_score: Optional[float] = None
    seo_score: Optional[float] = None
    aeo_score: Optional[float] = None
    geo_score: Optional[float] = None
    report_path: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    results: list[AuditResultSummary] = Field(default_factory=list)
    progress_percent: float = 0.0

    model_config = {"from_attributes": True}


class AuditDetailResponse(BaseModel):
    result: AuditResultSummary
    checks: list[CheckResultSchema]
    recommendations: list[str]


class HistoryResponse(BaseModel):
    jobs: list[AuditJobResponse]
    total: int


class DashboardStats(BaseModel):
    total_jobs: int
    completed_jobs: int
    total_urls_audited: int
    average_overall_score: Optional[float] = None
    average_seo_score: Optional[float] = None
    average_aeo_score: Optional[float] = None
    average_geo_score: Optional[float] = None
    recent_jobs: list[AuditJobResponse] = Field(default_factory=list)
