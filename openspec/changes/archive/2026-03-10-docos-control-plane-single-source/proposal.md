---
id: CHG-20260310-docos-control-plane-single-source
status: draft
owner: architecture-committee
date: 2026-03-10
summary: Eliminate dual-source DocOS registry synchronization by enforcing filesystem as the single control-plane source in rollout batches.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - docs/ssot/planning/02/06-unattended-execution-full-roadmap.md
  - docs/ssot/planning/02/07-enterprise-agentic-master-execution-plan.md
---

# DocOS Control Plane Single-Source Enforcement

---

## Summary

Replaced dual-source DocOS registry synchronization in rollout control-plane checks with a single
canonical filesystem source to eliminate avoidable drift.

---

## Why

Strict cutover stage rollout failed in `docs_governance` because DocOS batch checks depended on two
different registry synchronization sources (`registry-md` and `filesystem`). This dual-source model
creates avoidable drift and conflicts with the no-legacy, single-authority principle.

---

## Impacted Modules

- [scripts/run/run_docos_rollout.py](../../../../scripts/run/run_docos_rollout.py)
- [tests/unit/scripts/test_run_docos_rollout.py](../../../../tests/unit/scripts/test_run_docos_rollout.py)
- `docs/ssot/planning/02/06-unattended-execution-full-roadmap.md`
- `docs/ssot/planning/02/07-enterprise-agentic-master-execution-plan.md`

---

## Spec Delta

1. Make DocOS batch-02 control-plane sync use `filesystem` as the canonical source.
1. Keep batch-06 final consistency check on the same source and contract.
1. Add unit-test coverage to prevent regression back to `registry-md` dependency in rollout flow.

---

## Risks

- Existing processes that assumed `registry-md` as rollout source need to switch to filesystem
  semantics.

- If registry generation is skipped before check mode, rollout can still fail as expected.

---

## Validation

- `python -m ruff check scripts/run/run_docos_rollout.py tests/unit/scripts/test_run_docos_rollout.py`
- `python -m pytest --no-cov tests/unit/scripts/test_run_docos_rollout.py`
- `python -m scripts.docs.generate_ssot_views --source filesystem --prune`
- `python -m scripts.run.run_docos_rollout --mode check --from batch-02 --to batch-02 --fail-fast`
- `python -m scripts.run.run_docos_rollout --mode check --from batch-06 --to batch-06 --fail-fast`

---

## Rollback

Revert this change set as one unit to restore the previous batch-02 source configuration.

---

## Migration Notes

DocOS rollout control-plane checks now assume filesystem as canonical source. No compatibility layer
is retained for legacy dual-source behavior.

---

## Evidence

- Strict cutover-stage failure root cause pointed to mixed-source registry drift in
  `docs_governance`.

- Updated rollout command now uses filesystem source consistently for batch-02 and batch-06 flows.
