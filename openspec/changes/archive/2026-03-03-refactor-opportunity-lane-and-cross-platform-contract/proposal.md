---
id: CHG-20260303-refactor-opportunity-lane-and-cross-platform-contract
status: accepted
owner: unassigned
date: 2026-03-03
summary: Added a refactor-opportunity discovery + task-sync lane for maintenance flows.
links:
  spec:
  decision:
ssot_refs: []
---

# Refactor Opportunity Lane And Cross-Platform Contract

---

## Summary

- Added a refactor-opportunity discovery + task-sync lane for maintenance flows.
- Extended cross-platform compatibility checks with a dedicated config file.
- Updated policy runner and runbook registry wiring for the new maintenance lane.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.config/ci/cross-platform-compat.toml](../../../../.config/ci/cross-platform-compat.toml)
- [scripts/checks/check_cross_platform_compat.py](../../../../scripts/checks/check_cross_platform_compat.py)
- [scripts/maintenance/discover_refactor_opportunities.py](../../../../scripts/maintenance/discover_refactor_opportunities.py)
- [scripts/maintenance/sync_refactor_opportunity_tasks.py](../../../../scripts/maintenance/sync_refactor_opportunity_tasks.py)
- [scripts/maintenance/run_destructive_refactor_lane.py](../../../../scripts/maintenance/run_destructive_refactor_lane.py)
- [scripts/maintenance/autonomous_evolve.py](../../../../scripts/maintenance/autonomous_evolve.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- `docs/ssot/guides/reference/runbook-registry.md`

---

## Spec Delta

- Added runnable maintenance modules for refactor opportunity detection and
  legacy control-plane v2 task synchronization.

- Added configurable cross-platform compatibility policy source.

---

## Risks

- New maintenance automation may create noisy opportunities if telemetry
  thresholds are tuned too low.

- Cross-platform policy drift can occur if config and docs are not updated
  together.

---

## Validation

- `python -m pytest -n0 tests/unit/scripts/test_check_cross_platform_compat.py`
- `python -m scripts.maintenance.harden_collaboration --apply --refresh-cli-metadata`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Run `python -m scripts.maintenance.discover_refactor_opportunities` to refresh
  ranked opportunities.

- Run `python -m scripts.maintenance.sync_refactor_opportunity_tasks --apply` to
  project accepted opportunities into legacy control-plane v2 tasks.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
