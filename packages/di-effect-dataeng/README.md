# di-effect-dataeng

Data engineering helpers for di-effect.

Focus:
- Data asset wrappers and metadata
- Transform step orchestration
- Data quality checks + built-in catalog
- Cost estimation and budget guardrails
- Platform IO connector helpers (RDBMS/Redis/object store)

Notes:
- Redis connectors target the Redis protocol; Dragonfly is compatible when used as a drop-in.

Public API notes:
- `di_effect_dataeng.assets.DataAsset`
- `di_effect_dataeng.transforms.step.TransformStep`
- `di_effect_dataeng.transforms.runner.run_transforms`
- `di_effect_dataeng.quality.DataQualityCheck`
- `di_effect_dataeng.quality.run_quality_checks`
- `di_effect_dataeng.checks.check_row_count`
- `di_effect_dataeng.checks.check_schema_columns`
- `di_effect_dataeng.checks.check_drift_psi`
- `di_effect_dataeng.checks.check_drift_ks`
- `di_effect_dataeng.checks.resolve_quality_checks`
- `di_effect_dataeng.dataframes.asset_to_polars`
- `di_effect_dataeng.cost.CostProfile`
- `di_effect_dataeng.cost.estimate_run_cost`
- `di_effect_dataeng.cost.evaluate_budget`
- `di_effect_dataeng.io_connectors.registry.register_dolphindb_io`
- `di_effect_dataeng.io_connectors.registry.register_file_io`
- `di_effect_dataeng.io_connectors.read_file_source`
- `di_effect_dataeng.io_connectors.registry.register_object_store_io`
- `di_effect_dataeng.io_connectors.registry.register_rdbms_io`
- `di_effect_dataeng.io_connectors.registry.register_redis_snapshot_io`
- `di_effect_dataeng.io_connectors.write_file_sink`
