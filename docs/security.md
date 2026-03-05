# Security

## Goals

- Enforce **secure-by-default** patterns for platform/IaC changes.
- Make changes **auditable** (who, what, when, why; approvals; correlations).
- Avoid secrets leakage in code, logs, and artifacts.

## Controls implemented by this repo

### Secrets handling

- Inputs under `examples/` are sanitized and contain no secrets.
- `artifacts/` is gitignored and must never contain secrets.
- `.gitignore` blocks `.env*`, keys (`*.pem`, `*.key`), and common credential patterns.

### Least privilege (IAM)

The analyzer flags:

- Wildcard actions like `"*"` or `"iam:*"` on privileged roles
- Wildcard resources (`"Resource": "*"`) on sensitive actions
- Missing change-approval boundaries for high-risk operations

### Auditability

The analyzer expects an audit log with:

- Change requests (with a unique `change_id`)
- Approval events (who approved, when)
- CI/CD runs (what ran, commit SHA, environment)
- Apply/release events linked to the same `change_id`
- Incident events linked via `correlation_id`

## Operational guardrails

- Mandatory runbooks tied to the three pain points:
  - IaC drift remediation
  - Safe releases / rollback readiness
  - AI inference incident triage

## Suggested real-world extensions (no code changes required)

The JSON/TOML input formats are designed so you can plug in real exporters later:

- Terraform plan JSON → `desired_state.json`
- Cloud inventory snapshots → `current_state.json`
- CI/CD metadata → `pipeline.json`
- SIEM/audit streams → `audit_log.jsonl`

