# Tasks: Optimize hook batching and artifact path defaults

- [ ] Batch changed Python targets by `packages/<name>` in `target_batches.py`
- [ ] Honor manifest-scoped changed-file sets in `check_package_data_layout.py` and `check_config_layout.py`
- [ ] Enforce migrated scripts use shared artifact-path defaults in `check_artifact_path_defaults.py`
- [ ] Update `run_policy.py` to enforce artifact path policy gate
- [ ] Verify hook latency improvement and no coverage regression
