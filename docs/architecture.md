# Architecture

This repository demonstrates a pragmatic way to reduce:

1. **Infrastructure drift & fragile automation** (IaC consistency, reviewability, and drift signals)
2. **Delivery friction** (fast, repeatable CI/CD gates with evidence and rollback readiness)
3. **Reliability under real on-call pressure** (auditability, runbooks, and incident-friendly outputs)

It is intentionally **vendor-neutral** and runnable offline using sample inputs in `examples/`.

## High-level flow

**Inputs → Checks → Artifacts → Action**

- Inputs: `examples/` (TOML/JSON/JSONL)
- Checks: `portfolio_proof` (standard library only)
- Outputs: `artifacts/report.md` + `artifacts/findings.json`
- Actions: runbooks in `docs/runbooks/`

### Components

- `src/portfolio_proof/io.py`
  - Loads TOML/JSON/JSONL inputs
  - Normalizes errors into readable messages (good for CI logs)
- `src/portfolio_proof/checks.py`
  - Runs deterministic controls:
    - IaC pinning + cross-environment consistency
    - Drift detection from desired vs current snapshots
    - CI/CD release gates and audit evidence requirements
    - Reliability / on-call readiness (SLOs, on-call ownership, incident hooks)
    - IAM guardrails (least privilege checks) and audit trail completeness
- `src/portfolio_proof/reporting.py`
  - Writes a human-readable report for review and handoffs to on-call

## Threat model notes (lightweight)

### Key risks this repo targets

- **Unauthorized changes** to infra or AI runtime due to weak IAM or missing approvals.
- **Silent drift** between desired configuration and production reality.
- **Risky releases** without gates (tests/evals), rollback plan, or audit evidence.
- **Operational surprises** (missing SLOs, missing runbooks, poor incident correlation).

### Out of scope (by design)

- Executing real Terraform or Kubernetes calls.
- Interacting with cloud provider APIs.
- Storing/processing secrets.

This repo focuses on **deterministic validation** that can run in CI before any real apply/deploy happens.

