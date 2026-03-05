from __future__ import annotations

import datetime as dt
from collections import defaultdict
from typing import Any, Iterable

from .model import Finding, Severity


PAIN_IAC = "Infrastructure drift & fragile automation"
PAIN_DELIVERY = "Delivery friction & risky releases"
PAIN_RELIABILITY = "Reliability under real on-call pressure"


def _is_unpinned(version: str) -> bool:
    version = version.strip()
    if not version:
        return True
    if version.lower() in {"latest", "main", "master"}:
        return True
    if "*" in version or ">" in version or "<" in version:
        return True
    return False


def _find_in_audit(events: list[dict[str, Any]], *, event_type: str) -> list[dict[str, Any]]:
    return [e for e in events if e.get("type") == event_type]


def check_iac_consistency(environments: dict[str, dict[str, Any]]) -> list[Finding]:
    findings: list[Finding] = []
    tf_versions = {name: env["terraform_version"] for name, env in environments.items()}
    unique_tf = sorted(set(tf_versions.values()))
    if len(unique_tf) != 1:
        findings.append(
            Finding(
                finding_id="IAC001",
                severity=Severity.HIGH,
                pain_point=PAIN_IAC,
                title="Terraform versions differ across environments",
                evidence=f"terraform_version per env: {tf_versions}",
                recommendation="Pin a single Terraform version across environments to keep diffs reviewable and reduce drift.",
                runbook="docs/runbooks/01-iac-drift.md",
            )
        )
    for env_name, tf_version in tf_versions.items():
        if _is_unpinned(tf_version):
            findings.append(
                Finding(
                    finding_id="IAC002",
                    severity=Severity.CRITICAL,
                    pain_point=PAIN_IAC,
                    title="Unpinned Terraform version",
                    evidence=f"{env_name}: terraform_version={tf_version!r}",
                    recommendation="Use an exact Terraform version (e.g. 1.6.6) across all environments.",
                    runbook="docs/runbooks/01-iac-drift.md",
                )
            )

    provider_versions: dict[str, dict[str, str]] = {
        env_name: {k: str(v) for k, v in env.get("providers", {}).items()} for env_name, env in environments.items()
    }
    provider_matrix: dict[str, set[str]] = defaultdict(set)
    for env_name, providers in provider_versions.items():
        for provider, version in providers.items():
            provider_matrix[provider].add(f"{env_name}:{version}")
            if _is_unpinned(version):
                findings.append(
                    Finding(
                        finding_id="IAC003",
                        severity=Severity.CRITICAL,
                        pain_point=PAIN_IAC,
                        title="Unpinned provider version",
                        evidence=f"{env_name}: {provider}={version!r}",
                        recommendation="Pin provider versions to prevent breaking changes and review noise across environments.",
                        runbook="docs/runbooks/01-iac-drift.md",
                    )
                )

    for provider, versions in provider_matrix.items():
        normalized = {v.split(":", 1)[1] for v in versions}
        if len(normalized) != 1:
            findings.append(
                Finding(
                    finding_id="IAC004",
                    severity=Severity.HIGH,
                    pain_point=PAIN_IAC,
                    title="Provider versions differ across environments",
                    evidence=f"{provider}: {sorted(versions)}",
                    recommendation="Align provider versions across environments to keep changes predictable and drift signals meaningful.",
                    runbook="docs/runbooks/01-iac-drift.md",
                )
            )

    for env_name, env in environments.items():
        backend = env.get("backend", {})
        if not backend.get("remote_state"):
            findings.append(
                Finding(
                    finding_id="IAC005",
                    severity=Severity.HIGH,
                    pain_point=PAIN_IAC,
                    title="Remote state not enabled",
                    evidence=f"{env_name}: backend.remote_state={backend.get('remote_state')!r}",
                    recommendation="Use remote state with locking and encryption to prevent state corruption and reduce drift.",
                    runbook="docs/runbooks/01-iac-drift.md",
                )
            )
        if not backend.get("locking"):
            findings.append(
                Finding(
                    finding_id="IAC006",
                    severity=Severity.HIGH,
                    pain_point=PAIN_IAC,
                    title="State locking not enabled",
                    evidence=f"{env_name}: backend.locking={backend.get('locking')!r}",
                    recommendation="Enable state locking to avoid concurrent applies that create drift and outages.",
                    runbook="docs/runbooks/01-iac-drift.md",
                )
            )

    return findings


def _index_resources(state: dict[str, Any]) -> dict[str, dict[str, Any]]:
    resources = state.get("resources", [])
    by_id: dict[str, dict[str, Any]] = {}
    for r in resources:
        rid = str(r.get("id") or "")
        if not rid:
            continue
        by_id[rid] = r
    return by_id


def check_drift(desired_state: dict[str, Any], current_state: dict[str, Any], *, max_drift: int) -> list[Finding]:
    desired = _index_resources(desired_state)
    current = _index_resources(current_state)

    missing = sorted(set(desired) - set(current))
    extra = sorted(set(current) - set(desired))
    changed: list[str] = []
    for rid in sorted(set(desired) & set(current)):
        if desired[rid].get("hash") != current[rid].get("hash"):
            changed.append(rid)

    drift_count = len(missing) + len(extra) + len(changed)
    findings: list[Finding] = []

    if drift_count == 0:
        findings.append(
            Finding(
                finding_id="DRIFT000",
                severity=Severity.INFO,
                pain_point=PAIN_IAC,
                title="No drift detected in snapshots",
                evidence="desired_state.json and current_state.json match by resource id/hash.",
                recommendation="Keep scheduled drift checks and require approvals for break-glass changes.",
                runbook="docs/runbooks/01-iac-drift.md",
            )
        )
        return findings

    severity = Severity.MEDIUM if drift_count <= max_drift else Severity.HIGH
    findings.append(
        Finding(
            finding_id="DRIFT001",
            severity=severity,
            pain_point=PAIN_IAC,
            title="Drift detected between desired and current snapshots",
            evidence=f"missing={missing}, extra={extra}, changed={changed} (total={drift_count})",
            recommendation="Correlate drift to an approved change_id and remediate via reviewed IaC. See runbook for safe paths.",
            runbook="docs/runbooks/01-iac-drift.md",
            metadata={"drift_count": drift_count},
        )
    )
    return findings


def check_pipeline(pipeline: dict[str, Any], *, required_stages: Iterable[str]) -> list[Finding]:
    stages = [str(s) for s in pipeline.get("stages", [])]
    missing = [s for s in required_stages if s not in stages]
    findings: list[Finding] = []
    if missing:
        findings.append(
            Finding(
                finding_id="CICD001",
                severity=Severity.HIGH,
                pain_point=PAIN_DELIVERY,
                title="Pipeline is missing required safety stages",
                evidence=f"missing stages: {missing}; present stages: {stages}",
                recommendation="Add deterministic gates (tests, policy, plan review, eval regression) to reduce rollbacks and delivery friction.",
                runbook="docs/runbooks/02-cicd-release-safety.md",
            )
        )
    strategy = pipeline.get("release_strategy", {})
    if strategy.get("type") not in {"canary", "progressive"}:
        findings.append(
            Finding(
                finding_id="CICD002",
                severity=Severity.MEDIUM,
                pain_point=PAIN_DELIVERY,
                title="Release strategy is not progressive",
                evidence=f"release_strategy.type={strategy.get('type')!r}",
                recommendation="Prefer canary/progressive rollouts with explicit rollback readiness to make releases safer and faster.",
                runbook="docs/runbooks/02-cicd-release-safety.md",
            )
        )
    if not strategy.get("rollback_plan"):
        findings.append(
            Finding(
                finding_id="CICD003",
                severity=Severity.HIGH,
                pain_point=PAIN_DELIVERY,
                title="Rollback plan not defined",
                evidence="release_strategy.rollback_plan is missing/empty",
                recommendation="Document a rollback plan and validate it regularly so on-call can react quickly.",
                runbook="docs/runbooks/02-cicd-release-safety.md",
            )
        )
    return findings


def check_slo_and_oncall(slo: dict[str, Any], oncall: dict[str, Any], *, required_slos: Iterable[str]) -> list[Finding]:
    findings: list[Finding] = []
    slos = {s.get("name"): s for s in slo.get("slos", []) if isinstance(s, dict)}
    missing = [name for name in required_slos if name not in slos]
    if missing:
        findings.append(
            Finding(
                finding_id="REL001",
                severity=Severity.HIGH,
                pain_point=PAIN_RELIABILITY,
                title="Missing required SLOs",
                evidence=f"Missing SLOs: {missing}",
                recommendation="Define SLOs for availability, latency, and error rate so alerts match user impact.",
                runbook="docs/runbooks/03-ai-inference-incident.md",
            )
        )

    for key in ["primary", "secondary", "handoff"]:
        if not oncall.get(key):
            findings.append(
                Finding(
                    finding_id="REL002",
                    severity=Severity.HIGH,
                    pain_point=PAIN_RELIABILITY,
                    title="On-call ownership is incomplete",
                    evidence=f"operations/oncall.toml missing: {key}",
                    recommendation="Define primary/secondary ownership and a clear handoff process to reduce MTTR.",
                    runbook="docs/runbooks/03-ai-inference-incident.md",
                )
            )
            break
    return findings


def check_iam_least_privilege(iam: dict[str, Any]) -> list[Finding]:
    findings: list[Finding] = []
    roles = iam.get("roles", [])
    for role in roles:
        name = role.get("name", "<unknown>")
        statements = role.get("statements", [])
        for st in statements:
            actions = st.get("actions", [])
            resources = st.get("resources", [])
            if any(a == "*" or str(a).endswith(":*") for a in actions):
                findings.append(
                    Finding(
                        finding_id="SEC001",
                        severity=Severity.HIGH,
                        pain_point=PAIN_RELIABILITY,
                        title="IAM role contains wildcard actions",
                        evidence=f"role={name} actions={actions}",
                        recommendation="Replace wildcard permissions with least-privilege action lists and separate break-glass roles with approvals.",
                        runbook="docs/runbooks/03-ai-inference-incident.md",
                    )
                )
            if any(r == "*" for r in resources) and any("iam:" in str(a) or str(a) == "*" for a in actions):
                findings.append(
                    Finding(
                        finding_id="SEC002",
                        severity=Severity.HIGH,
                        pain_point=PAIN_RELIABILITY,
                        title="IAM role contains wildcard resource for privileged actions",
                        evidence=f"role={name} actions={actions} resources={resources}",
                        recommendation="Scope resources and actions tightly; require approvals for privilege escalation paths.",
                        runbook="docs/runbooks/03-ai-inference-incident.md",
                    )
                )
    return findings


def check_audit_trail(audit_events: list[dict[str, Any]], *, max_event_age_days: int) -> list[Finding]:
    findings: list[Finding] = []

    changes = _find_in_audit(audit_events, event_type="change_requested")
    approvals = _find_in_audit(audit_events, event_type="change_approved")
    applies = _find_in_audit(audit_events, event_type="apply")
    incidents = _find_in_audit(audit_events, event_type="incident")

    if not changes or not approvals or not applies:
        findings.append(
            Finding(
                finding_id="AUD001",
                severity=Severity.HIGH,
                pain_point=PAIN_DELIVERY,
                title="Audit trail missing core events for safe changes",
                evidence=f"change_requested={len(changes)} change_approved={len(approvals)} apply={len(applies)}",
                recommendation="Emit change request, explicit approval, and apply/release events with shared change_id to make reviews and incidents faster.",
                runbook="docs/runbooks/02-cicd-release-safety.md",
            )
        )

    approvals_by_change = {a.get("change_id") for a in approvals if a.get("change_id")}
    for app in applies:
        cid = app.get("change_id")
        if cid and cid not in approvals_by_change:
            findings.append(
                Finding(
                    finding_id="AUD002",
                    severity=Severity.CRITICAL,
                    pain_point=PAIN_DELIVERY,
                    title="Apply event without recorded approval",
                    evidence=f"apply change_id={cid!r} lacks matching approval event",
                    recommendation="Require approvals for production-impacting applies and record them in the audit stream.",
                    runbook="docs/runbooks/02-cicd-release-safety.md",
                )
            )

    now = dt.datetime.now(tz=dt.timezone.utc)
    stale: list[str] = []
    for ev in audit_events:
        ts = ev.get("ts_utc")
        if not ts:
            continue
        try:
            when = dt.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        except ValueError:
            continue
        age_days = (now - when).days
        if age_days > max_event_age_days:
            stale.append(f"{ev.get('type')}@{ts}")
    if stale:
        findings.append(
            Finding(
                finding_id="AUD003",
                severity=Severity.LOW,
                pain_point=PAIN_RELIABILITY,
                title="Audit events appear stale relative to current time",
                evidence=f"stale_events={stale[:5]} (and {max(0, len(stale)-5)} more)",
                recommendation="Ensure audit streams reflect current operations in production and are retained for incident investigations.",
                runbook="docs/runbooks/03-ai-inference-incident.md",
            )
        )

    if not incidents:
        findings.append(
            Finding(
                finding_id="AUD004",
                severity=Severity.INFO,
                pain_point=PAIN_RELIABILITY,
                title="No incident events in audit sample",
                evidence="incident=0 in audit log sample",
                recommendation="Ensure incident events (start/mitigation/resolve) are captured with correlation IDs for faster MTTR.",
                runbook="docs/runbooks/03-ai-inference-incident.md",
            )
        )

    return findings


def required_runbooks_present(required_runbooks: Iterable[str]) -> list[Finding]:
    missing = [p for p in required_runbooks if not p]
    if missing:
        return [
            Finding(
                finding_id="DOC001",
                severity=Severity.HIGH,
                pain_point=PAIN_RELIABILITY,
                title="Required runbooks list is invalid",
                evidence=f"Empty runbook paths: {missing}",
                recommendation="Ensure required runbooks are listed and present so on-call has immediate guidance.",
                runbook=None,
            )
        ]
    return []

