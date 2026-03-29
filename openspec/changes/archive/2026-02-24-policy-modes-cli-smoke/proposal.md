---
id: CHG-20260224-policy-modes-cli-smoke
status: accepted
owner: unassigned
date: 2026-02-24
summary: Added policy mode selection (fast/full/scheduled) to run_policy and CI templates.
links:
  spec:
  decision:
ssot_refs: []
---

# Policy Modes and CLI Smoke Acceleration

---

## Summary

- Added policy mode selection (fast/full/scheduled) to run_policy and CI templates.
- Fast mode now defaults to changed-only and skips CLI --version smoke checks for speed.
- Documented policy mode and CI toggles in the runbook.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [.config/ci/github-actions.yml.template](../../../../.config/ci/github-actions.yml.template)
- [.config/ci/gitlab-ci.yml.template](../../../../.config/ci/gitlab-ci.yml.template)
- [.config/ci/README.md](../../../../.config/ci/README.md)
- docs/ssot/guides/reference/runbook-registry.md

---

## Spec Delta

- None.

---

## Risks

- Low: fast mode skips CLI --version checks; scheduled/full modes retain full coverage.

---

## Validation

- python -m scripts.run.run_policy --list --json

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Use DI_EFFECT_POLICY_MODE=full for complete local runs; CI uses scheduled mode on cron.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
