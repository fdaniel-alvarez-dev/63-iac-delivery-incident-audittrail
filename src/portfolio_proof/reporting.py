from __future__ import annotations

import json
import pathlib
from dataclasses import asdict

from .model import Finding, Severity, ValidationResult


def _severity_rank(sev: Severity) -> int:
    order = {
        Severity.CRITICAL: 50,
        Severity.HIGH: 40,
        Severity.MEDIUM: 30,
        Severity.LOW: 20,
        Severity.INFO: 10,
    }
    return order.get(sev, 0)


def write_findings_json(path: pathlib.Path, findings: list[Finding]) -> None:
    payload = [asdict(f) for f in findings]
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_report_md(path: pathlib.Path, result: ValidationResult) -> None:
    by_pain: dict[str, list[Finding]] = {}
    for f in sorted(result.findings, key=lambda x: (-_severity_rank(x.severity), x.finding_id)):
        by_pain.setdefault(f.pain_point, []).append(f)

    pain_order = [
        "Infrastructure drift & fragile automation",
        "Delivery friction & risky releases",
        "Reliability under real on-call pressure",
    ]

    lines: list[str] = []
    lines.append("# Portfolio Proof Report")
    lines.append("")
    lines.append(f"- Validation: {'PASS' if result.ok else 'FAIL'} (exit_code={result.exit_code})")
    lines.append(f"- Summary: {result.summary}")
    lines.append("")
    lines.append("## Pain points → evidence → guardrails")
    lines.append("")
    for pain in pain_order:
        fs = by_pain.get(pain, [])
        lines.append(f"### {pain}")
        lines.append("")
        if not fs:
            lines.append("- **INFO** `NONE` — No findings for this pain point in the current inputs.")
            lines.append("")
            continue
        for f in fs:
            runbook = f" (runbook: `{f.runbook}`)" if f.runbook else ""
            lines.append(f"- **{f.severity.value}** `{f.finding_id}` — {f.title}{runbook}")
            lines.append(f"  - Evidence: {f.evidence}")
            lines.append(f"  - Recommendation: {f.recommendation}")
        lines.append("")

    lines.append("## What to do next")
    lines.append("")
    lines.append("- Use the linked runbooks for concrete remediation steps.")
    lines.append("- Run `make demo` to regenerate this report deterministically.")
    lines.append("- Run `make test` to validate the analyzer behavior.")
    lines.append("")

    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
