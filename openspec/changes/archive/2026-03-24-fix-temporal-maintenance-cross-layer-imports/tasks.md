# Tasks: Fix Temporal maintenance cross-layer imports

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-03-28

---

## Completed Work

---

## 1. Change Preparation

- [x] 1.1 Capture proposal rationale in `proposal.md`
- [x] 1.2 Capture delta requirements in [OpenSpec architecture-oriented spec group](../../../specs/README.md#architecture-oriented)
- [x] 1.3 Capture technical approach in `design.md`

---

## 2. Runtime Boundary Fixes

- [x] 2.1 Replace the static governance import with runtime module loading in `manage_temporal_runtime.py`
- [x] 2.2 Replace the static orchestration import with runtime module loading hooks in `manage_temporal_schedules.py`
- [x] 2.3 Replace the static orchestration import with runtime module loading in `run_temporal_worker.py`
- [x] 2.4 Resolve integration env constants in `examples/quant_scenarios/_daily_factor_pipeline/constants.py` through runtime tooling lookup

---

## 3. Validation

- [x] 3.1 Verify the cross-layer import check passes
- [x] 3.2 Run the Temporal-related tests
