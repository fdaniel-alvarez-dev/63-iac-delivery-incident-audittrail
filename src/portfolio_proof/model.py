from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class Severity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


@dataclass(frozen=True)
class Finding:
    finding_id: str
    severity: Severity
    pain_point: str
    title: str
    evidence: str
    recommendation: str
    runbook: str | None = None
    metadata: dict[str, Any] | None = None


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    exit_code: int
    summary: str
    findings: list[Finding]

