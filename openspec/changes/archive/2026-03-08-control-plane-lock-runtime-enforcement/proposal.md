---
id: CHG-20260308-control-plane-lock-runtime-enforcement
status: draft
owner: architecture-committee
date: 2026-03-08
summary: Enforce single-master control-plane lock semantics in runtime preflight and workflow entrypoints.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-007-provider-boundary-and-single-master-enforcement.md
ssot_refs:

  - docs/ssot/planning/02/09-provider-readiness-boundary-productionization-plan.md
  - docs/ssot/planning/02/10-authority-lock-gitlab-single-master-plan.md
  - docs/ssot/planning/02/11-provider-authority-acceptance-gate-catalog.md
---

# Control-Plane Lock Runtime Enforcement

---

## Summary

Implement runtime enforcement for the GitLab-first single-master policy by extending provider policy
parsing, lock-state evaluation, and workflow preflight behavior.

---

## Why

- Runtime enforcement must match the documented provider-authority acceptance gates.
- Adapter-only providers must not silently become lifecycle authority.
- Workflow preflight must fail fast on lock violations in unattended execution.

---

## Impacted Modules

- [.config/tooling/repo/work_tracking.toml](../../../../.config/tooling/repo/work_tracking.toml)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking_policy.py)
- [packages/di-effect-tooling/src/di_effect_tooling/work_tracking/provider.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/provider.py)
- [$label](../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/__init__.py)
- [scripts/run/run_work_tracking_provider.py](../../../../scripts/run/run_work_tracking_provider.py)
- [scripts/run/run_agentic_workflow.py](../../../../scripts/run/run_agentic_workflow.py)
- [tests/unit/di_effect_tooling/test_work_tracking_policy.py](../../../../tests/unit/di_effect_tooling/test_work_tracking_policy.py)
- [tests/unit/di_effect_tooling/test_work_tracking_provider.py](../../../../tests/unit/di_effect_tooling/test_work_tracking_provider.py)
- [tests/unit/scripts/test_run_work_tracking_provider.py](../../../../tests/unit/scripts/test_run_work_tracking_provider.py)
- [tests/unit/scripts/test_run_agentic_workflow.py](../../../../tests/unit/scripts/test_run_agentic_workflow.py)

---

## Spec Delta

- Add `control_plane.single_master` and `control_plane.adapter_only` policy semantics.
- Add control-plane lock status fields to provider runtime payloads.
- Enforce provider lock validation as a required workflow preflight step.

---

## Risks

- Existing local workflows that relied on adapter-as-master behavior will now fail.
- Misconfigured MCP profile/provider combinations fail earlier in startup.

---

## Validation

- `pytest --no-cov -q tests/unit/di_effect_tooling/test_work_tracking_policy.py`
  `tests/unit/di_effect_tooling/test_work_tracking_provider.py`
  `tests/unit/scripts/test_run_work_tracking_provider.py`
  `tests/unit/scripts/test_run_agentic_workflow.py`

- `python -m scripts.checks.check_spec_deltas`
- `python -m scripts.run.run_compliance_report`
- `python -m scripts.run.run_doc_checks_fast`

---

## Rollback

- Revert this change set as one unit.
- Remove the `[control_plane]` block and restore pre-lock provider behavior.

---

## Migration Notes

- GitLab remains the single authoritative lifecycle provider.
- YouTrack is explicitly adapter-only unless policy and workflow flags are changed.

---

## Evidence

- Unit tests and gate command outputs attached in CI/local logs.
