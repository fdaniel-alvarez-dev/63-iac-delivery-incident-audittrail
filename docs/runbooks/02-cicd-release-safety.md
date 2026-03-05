# Runbook: Safe Release Gates & Rollback Readiness

## When to use

- Releases are slow, flaky, or require manual heroics.
- You need consistent gates for platform/IaC and AI runtime changes.

## Objective

Reduce delivery friction while lowering rollout risk through **deterministic gates** and **ready-to-use rollback paths**.

## Steps

1. **Validate gates exist**
   - Unit tests and integration (mocked) tests
   - IaC validation + plan review
   - Policy checks (least privilege / audit requirements)
   - Regression evaluation for AI changes (offline metadata in this repo)
2. **Make approvals explicit**
   - High-risk environments require approvals linked to `change_id`.
3. **Keep rollouts boring**
   - Prefer progressive rollout (canary / phased) over big-bang changes.
   - Require a rollback plan and verify it is documented.
4. **Capture audit evidence**
   - Record pipeline run metadata and the deploy/apply event with correlation IDs.

## Common failure patterns

- “Green” pipeline that skipped policy checks
- Deploy without correlation ID (hard to debug during incidents)
- No rollback plan or rollback not tested

