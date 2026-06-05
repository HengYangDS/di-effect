# di-effect Examples Reference

## Commands

```bash
di-effect repo workflow examples --example examples.core.dependency_injection.injector_basics
di-effect repo workflow examples --example examples.pipeline_dsl.pipeline_hello_world
di-effect repo workflow examples --example examples.data_platform.cdc_pit.cdc_to_pit
di-effect repo workflow data-platform examples --include-e2e
```

Focused commands accept either a dotted module or a repository-relative Python path:

```bash
di-effect repo workflow examples --example examples/data_platform/quant/daily_factor_pipeline.py
```

---

## Canonical Subjects

| Subject        | Entry README                                         | Primary examples                                                                                                                              |
| -------------- | ---------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| Core contracts | [`core/README.md`](core/README.md)                   | `dependency_injection/`, `results/`, `effects/`, `advanced/`                                                                                  |
| Pipeline DSL   | [`pipeline_dsl/README.md`](pipeline_dsl/README.md)   | `pipeline_hello_world.py`, `pipeline.py`, `pipeline_steps.py`, `spec_plan_runner.py`                                                          |
| Data platform  | [`data_platform/README.md`](data_platform/README.md) | `ingestion/`, `cdc_pit/`, `fusion/`, `quant/`, `governance/`, `observability/`, `orchestration/`, `streaming/`, `feature_store/`, `hot_path/` |

---

## Pattern Lookup

| Pattern                           | File                                                                                                       |
| --------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| Dependency injection registration | [`core/dependency_injection/injector_basics.py`](core/dependency_injection/injector_basics.py)             |
| Dependency scopes                 | [`core/dependency_injection/injector_scopes.py`](core/dependency_injection/injector_scopes.py)             |
| Explicit error values             | [`core/results/result_basics.py`](core/results/result_basics.py)                                           |
| Result composition                | [`core/results/result_patterns.py`](core/results/result_patterns.py)                                       |
| Contextual deferred computation   | [`core/effects/effect_basics.py`](core/effects/effect_basics.py)                                           |
| Pipeline graph export             | [`pipeline_dsl/pipeline.py`](pipeline_dsl/pipeline.py)                                                     |
| Pipeline step decorators          | [`pipeline_dsl/pipeline_steps.py`](pipeline_dsl/pipeline_steps.py)                                         |
| CDC to point-in-time data         | [`data_platform/cdc_pit/cdc_to_pit.py`](data_platform/cdc_pit/cdc_to_pit.py)                               |
| Multi-source fusion               | [`data_platform/fusion/multi_source_fusion.py`](data_platform/fusion/multi_source_fusion.py)               |
| Quant factor workflow             | [`data_platform/quant/daily_factor_pipeline.py`](data_platform/quant/daily_factor_pipeline.py)             |
| Quality and lineage               | [`data_platform/governance/quality_lineage.py`](data_platform/governance/quality_lineage.py)               |
| Pipeline monitoring               | [`data_platform/observability/pipeline_monitoring.py`](data_platform/observability/pipeline_monitoring.py) |
| Orchestration with DI             | [`data_platform/orchestration/factor_scheduler.py`](data_platform/orchestration/factor_scheduler.py)       |
| Feature-store reference           | [`data_platform/feature_store/reference_pipeline.py`](data_platform/feature_store/reference_pipeline.py)   |

---

## Runtime Output

Examples may create local outputs through repo-owned commands. Those outputs must be routed to root
`var/` buckets such as `var/artifacts/`, `var/data/`, `var/reports/`, or `var/tmp/`.
[`examples/`](./) must not contain tracked runtime state.
