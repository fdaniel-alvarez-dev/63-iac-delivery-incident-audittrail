# Runbook: AI Inference Incident Triage (Platform)

## When to use

- Elevated latency, errors, or cost spikes in model inference.
- Suspected regression after a model/prompt/runtime change.

## Objective

Shorten MTTR by correlating releases, evaluations, and runtime behavior with a single incident timeline.

## Steps

1. **Stabilize**
   - If error rate is high: reduce blast radius (limit traffic, shed load, disable optional tools).
2. **Correlate**
   - Identify `correlation_id` for the incident.
   - Link it to the latest release/apply event (`change_id`) and pipeline run.
3. **Check regressions**
   - Review evaluation metadata (accuracy, latency, cost) and compare to baseline thresholds.
4. **Mitigate**
   - Roll back to last known good release if regression is confirmed.
   - If cost spike: enforce rate limits / caching and confirm guardrails.
5. **Recover and learn**
   - Ensure a post-incident note exists with what changed and what will prevent recurrence.

## Evidence to capture

- Correlated change + approval chain
- Impact window, mitigation steps, and rollback evidence

