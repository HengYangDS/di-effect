# Policy Modes and CLI Smoke Acceleration

## Date

2026-02-24

---

## Summary

- Added policy mode selection (fast/full/scheduled) to run_policy and CI templates.
- Fast mode now defaults to changed-only and skips CLI --version smoke checks for speed.
- Documented policy mode and CI toggles in the runbook.

---

## Impacted Modules

- scripts/run/run_policy.py
- .config/ci/github-actions.yml.template
- .config/ci/gitlab-ci.yml.template
- .config/ci/README.md
- docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md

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

## Migration Notes

- Use DI_EFFECT_POLICY_MODE=full for complete local runs; CI uses scheduled mode on cron.
