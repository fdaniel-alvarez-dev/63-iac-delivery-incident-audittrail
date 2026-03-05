# Runbook: IaC Drift Remediation

## When to use

- The `portfolio_proof validate` command fails with drift-related findings.
- You see unexpected differences between `desired_state` and `current_state`.

## Objective

Restore **reviewable, repeatable infrastructure** by making drift visible, actionable, and hard to reintroduce.

## Steps

1. **Confirm the scope**
   - Identify which resources drifted and which environment is affected.
   - Verify whether drift is expected (emergency change) or unexpected.
2. **Correlate to changes**
   - Look up drifted resources in the audit log (`examples/audit/audit_log.jsonl` format).
   - Confirm there is a `change_id` and a matching approval.
3. **Choose the safe remediation**
   - If drift is undesired: bring production back to desired via a reviewed change.
   - If drift reflects a valid change: update desired configuration and ensure versions are pinned.
4. **Prevent recurrence**
   - Enforce cross-environment consistency (versions, backends, required tags).
   - Ensure the pipeline requires `plan` + policy checks before apply.
5. **Close the loop**
   - Record the fix and link it to the incident/correlation ID if on-call was involved.

## Evidence to capture

- Drift summary from `artifacts/report.md`
- The approving identity (and timestamp)
- The commit SHA associated with the remediation

