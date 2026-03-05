# 63-iac-delivery-incident-audittrail

Portfolio-grade, deterministic demo that shows how to reduce:

- Infrastructure drift and fragile automation (reviewable, consistent IaC + drift signals)
- Delivery friction (repeatable CI/CD gates with rollback readiness and evidence)
- Reliability under real on-call pressure (auditability + runbooks + incident-friendly outputs)

This repo is vendor-neutral and runs **offline** with sample inputs under `examples/` using **Python standard library only**.

## Architecture (at a glance)

Inputs → checks → artifacts → runbooks

- Inputs: `examples/` (TOML/JSON/JSONL)
- Checks: `python3 -m portfolio_proof validate|report`
- Outputs: `artifacts/report.md` + `artifacts/findings.json`
- Runbooks: `docs/runbooks/`

More detail: `docs/architecture.md`.

## Quick start

```bash
make setup
make demo
```

Open `artifacts/report.md`.

## Demo (what to look for)

`make demo` generates `artifacts/report.md` showing:

- IaC consistency checks + drift between `examples/iac/desired_state.json` and `examples/iac/current_state.json`
- CI/CD required stages (tests, IaC plan, policy checks, AI regression eval metadata, audit emission)
- Audit trail completeness and approval correlation (`examples/audit/audit_log.jsonl`)
- Reliability readiness: SLOs + on-call ownership (`examples/operations/`)

Each finding links to a runbook so you can explain the “what” and the “now what” in an interview.

## CLI

```bash
PYTHONPATH=src python3 -m portfolio_proof report
PYTHONPATH=src python3 -m portfolio_proof validate
```

## Security

- No secrets are required or stored.
- `artifacts/` is gitignored by design.
- `.gitignore` blocks `.env*`, keys, common credential patterns, and Terraform state.

Details: `docs/security.md`.

## Out of scope (intentional)

- Talking to real cloud APIs or executing Terraform/Kubernetes.
- Managing real secrets.

The point is to make the **controls deterministic** so you can run them in CI before any real deploy/apply.
