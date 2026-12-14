"""Shared types for audit engine check results."""

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any, Optional


class CheckStatus(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    WARNING = "warning"
    NOT_TESTED = "not_tested"


@dataclass
class CheckResult:
    engine: str
    check_id: str
    category: str
    name: str
    status: CheckStatus
    message: str
    evidence: Optional[str] = None
    recommendation: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        return data


def score_from_checks(checks: list[CheckResult]) -> Optional[float]:
    """Score excludes not_tested checks. Returns None if no scored checks."""
    scored = [
        c
        for c in checks
        if c.status in (CheckStatus.PASSED, CheckStatus.FAILED, CheckStatus.WARNING)
    ]
    if not scored:
        return None
    passed = sum(1 for c in scored if c.status == CheckStatus.PASSED)
    # Warnings count as half credit toward score denominator weight.
    warnings = sum(1 for c in scored if c.status == CheckStatus.WARNING)
    failed = sum(1 for c in scored if c.status == CheckStatus.FAILED)
    weight = passed + failed + warnings
    if weight == 0:
        return None
    raw = (passed + (0.5 * warnings)) / weight * 100.0
    return round(raw, 1)


def count_statuses(checks: list[CheckResult]) -> dict[str, int]:
    return {
        "passed_count": sum(1 for c in checks if c.status == CheckStatus.PASSED),
        "failed_count": sum(1 for c in checks if c.status == CheckStatus.FAILED),
        "warning_count": sum(1 for c in checks if c.status == CheckStatus.WARNING),
        "not_tested_count": sum(1 for c in checks if c.status == CheckStatus.NOT_TESTED),
    }


def ai_not_tested(engine: str, check_id: str, category: str, name: str) -> CheckResult:
    return CheckResult(
        engine=engine,
        check_id=check_id,
        category=category,
        name=name,
        status=CheckStatus.NOT_TESTED,
        message="Requires optional AI integration. Core audit continues without an API key.",
        evidence="requires_optional_ai_integration",
        recommendation="Enable AI_ENABLED and set AI_API_KEY in .env to activate this check later.",
    )
