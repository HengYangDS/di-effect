# Tasks: Fix Temporal maintenance cross-layer imports

## Status

- State: ready-for-implementation
- Progress: 3/9 completed
- Last Updated: 2026-03-24

## 1. Change Preparation

- [x] 1.1 Capture proposal rationale in `proposal.md`
- [x] 1.2 Capture delta requirements in `specs/architecture/spec.md`
- [x] 1.3 Capture technical approach in `design.md`

## 2. Runtime Boundary Fixes

- [ ] 2.1 Replace the static governance import with runtime module loading in `manage_temporal_runtime.py`
- [ ] 2.2 Replace the static orchestration import with runtime module loading hooks in `manage_temporal_schedules.py`
- [ ] 2.3 Replace the static orchestration import with runtime module loading in `run_temporal_worker.py`
- [ ] 2.4 Resolve integration env constants in `examples/quant_scenarios/_daily_factor_pipeline/constants.py` through runtime tooling lookup

## 3. Validation

- [ ] 3.1 Verify the cross-layer import check passes
- [ ] 3.2 Run the Temporal-related tests
