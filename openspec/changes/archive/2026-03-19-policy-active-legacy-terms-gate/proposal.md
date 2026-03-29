---
id: CHG-20260319-policy-active-legacy-terms-gate
status: accepted
owner: unassigned
date: 2026-03-19
summary: Add optional run_policy gate for active-scope legacy runtime term enforcement.
links:
  spec:
  decision:
ssot_refs: []
---

# Policy active-scope legacy terms gate

---

## Summary

- Add policy env switch:
  `DI_EFFECT_POLICY_ACTIVE_SCOPE_LEGACY_TERMS`.

- Wire `run_policy` to execute
  `scripts.checks.check_active_legacy_terms` when enabled.

- Set `scheduled` policy mode default to enabled for this gate.
- Update tools env template and policy tests.
- Refresh execution-wave and planning index notes to reflect active-scope gate coverage.

---

## Why

- Keep day-to-day policy checks aligned with cutover `legacy_erasure` guardrails.
- Prevent legacy runtime brand residue from re-entering active control-plane surfaces.

---

## Validation

- `python -m ruff check scripts/run/policy/constants.py scripts/run/run_policy.py tests/unit/scripts/test_run_policy.py`
- `python -m pytest -q --no-cov tests/unit/scripts/test_run_policy.py`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [scripts/run/policy/constants.py](../../../../scripts/run/policy/constants.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- tests/unit/scripts/test_run_policy.py
- [.config/env/tools/.env.tools.example](../../../../.config/env/tools/.env.tools.example)
- docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md
- docs/ssot/planning/README.md
- docs/ssot/planning/02/README.md
- docs/ssot/planning/02/04-enterprise-agentic-full-picture-blueprint.md
- docs/ssot/planning/02/07-enterprise-agentic-master-execution-plan.md
- docs/ssot/planning/02/10-authority-lock-gitlab-single-master-plan.md
- docs/ssot/planning/02/13-information-architecture-canonicalization-plan.md

---

## Spec Delta

- None (policy gating extension only).

---

## Risks

- Low: optional gate remains disabled by default; no runtime behavior changes without opt-in.

---

## Rollback

- Set `DI_EFFECT_POLICY_ACTIVE_SCOPE_LEGACY_TERMS=false` or revert this change set.

---

## Migration Notes

- Recommended to enable in scheduled/local policy profiles after initial rollout.

---

## Evidence

- `tests/unit/scripts/test_run_policy.py`
