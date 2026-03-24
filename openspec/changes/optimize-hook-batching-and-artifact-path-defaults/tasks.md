# Tasks: Optimize hook batching and artifact path defaults

## Status

- State: ready-for-implementation
- Progress: 3/8 completed
- Last Updated: 2026-03-24

## 1. Change Preparation

- [x] 1.1 Capture proposal rationale in `proposal.md`
- [x] 1.2 Capture delta requirements in `specs/quality/spec.md`
- [x] 1.3 Capture technical approach in `design.md`

## 2. Hook and Policy Updates

- [ ] 2.1 Batch changed Python targets by `packages/<name>` in `target_batches.py`
- [ ] 2.2 Honor manifest-scoped changed-file sets in `check_package_data_layout.py` and `check_config_layout.py`
- [ ] 2.3 Enforce migrated scripts use shared artifact-path defaults in `check_artifact_path_defaults.py`
- [ ] 2.4 Update `run_policy.py` to enforce the artifact-path policy gate

## 3. Validation

- [ ] 3.1 Verify hook latency improvement and no coverage regression
