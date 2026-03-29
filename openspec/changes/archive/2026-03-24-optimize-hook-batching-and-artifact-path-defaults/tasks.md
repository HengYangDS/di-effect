# Tasks: Optimize hook batching and artifact path defaults

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-03-28

---

## Completed Work

---

## 1. Change Preparation

- [x] 1.1 Capture proposal rationale in `proposal.md`
- [x] 1.2 Capture delta requirements in [OpenSpec quality-oriented spec group](../../../specs/README.md#quality-oriented)
- [x] 1.3 Capture technical approach in `design.md`

---

## 2. Hook and Policy Updates

- [x] 2.1 Batch changed Python targets by `packages/<name>` in `target_batches.py`
- [x] 2.2 Honor manifest-scoped changed-file sets in `check_package_data_layout.py` and `check_config_layout.py`
- [x] 2.3 Enforce migrated scripts use shared artifact-path defaults in `check_artifact_path_defaults.py`
- [x] 2.4 Update `run_policy.py` to enforce the artifact-path policy gate

---

## 3. Validation

- [x] 3.1 Verify hook latency improvement and no coverage regression
