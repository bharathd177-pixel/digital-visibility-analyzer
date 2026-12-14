"""Score aggregation helpers."""

from __future__ import annotations

from statistics import mean
from typing import Optional

from app.engines.base import CheckResult, count_statuses, score_from_checks


def aggregate_engine_scores(checks: list[CheckResult]) -> dict[str, Optional[float]]:
    seo = [c for c in checks if c.engine == "seo"]
    aeo = [c for c in checks if c.engine == "aeo"]
    geo = [c for c in checks if c.engine == "geo"]
    seo_score = score_from_checks(seo) if seo else None
    aeo_score = score_from_checks(aeo) if aeo else None
    geo_score = score_from_checks(geo) if geo else None
    present = [s for s in (seo_score, aeo_score, geo_score) if s is not None]
    overall = round(mean(present), 1) if present else None
    counts = count_statuses(checks)
    return {
        "seo_score": seo_score,
        "aeo_score": aeo_score,
        "geo_score": geo_score,
        "overall_score": overall,
        **counts,
    }


def average(values: list[Optional[float]]) -> Optional[float]:
    nums = [v for v in values if v is not None]
    if not nums:
        return None
    return round(mean(nums), 1)
