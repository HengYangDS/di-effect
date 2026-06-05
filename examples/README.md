# di-effect Examples

[`examples/`](./) is the repository capability example surface. Its physical layout is the owner
contract: examples are grouped by stable subject, not by learning stage, delivery posture, runtime
state, or solution packaging.

## Directory Contract

| Path                               | Owner subject      | Contents                                                                                                                      |
| ---------------------------------- | ------------------ | ----------------------------------------------------------------------------------------------------------------------------- |
| [`core/`](core/)                   | Core contracts     | Dependency injection, `Result`, `Effect`, computation, and marker examples.                                                   |
| [`pipeline_dsl/`](pipeline_dsl/)   | Pipeline DSL       | Spec/Plan/Runner and step-composition examples plus pipeline notebooks.                                                       |
| [`data_platform/`](data_platform/) | Data platform      | Ingestion, CDC/PIT, fusion, quant, governance, observability, orchestration, streaming, feature-store, and hot-path examples. |
| [`_runtime/`](_runtime/)           | Shared helper code | Cross-example helper wiring only; not a semantic example family.                                                              |

Generated output, snapshots, test reports, caches, and local runtime data belong under the
repository root `var/`, never under [`examples/`](./).

The following roots are intentionally absent because they create a second owner or encode posture
instead of subject: `learning/`, `solutions/`, `fixtures/`, `_support/`, `production/`, and `var/`.

---

## Run

```bash
di-effect repo workflow examples --example examples.core.dependency_injection.injector_basics
di-effect repo workflow examples --example examples.pipeline_dsl.pipeline_hello_world
di-effect repo workflow data-platform examples --include-e2e
```

---

## Subject Map

### Core

| Example                                                                                        | Focus                                       |
| ---------------------------------------------------------------------------------------------- | ------------------------------------------- |
| [`core/dependency_injection/injector_basics.py`](core/dependency_injection/injector_basics.py) | Register and resolve dependencies.          |
| [`core/dependency_injection/injector_async.py`](core/dependency_injection/injector_async.py)   | Resolve dependencies across async work.     |
| [`core/results/result_basics.py`](core/results/result_basics.py)                               | Model expected errors with `Result`.        |
| [`core/results/result_patterns.py`](core/results/result_patterns.py)                           | Compose result-returning operations.        |
| [`core/effects/effect_basics.py`](core/effects/effect_basics.py)                               | Defer contextual computation with `Effect`. |
| [`core/effects/effect_patterns.py`](core/effects/effect_patterns.py)                           | Compose contextual effects.                 |
| [`core/advanced/markers.py`](core/advanced/markers.py)                                         | Use injection marker variants.              |
| [`core/advanced/lazy_dependencies.py`](core/advanced/lazy_dependencies.py)                     | Break dependency cycles explicitly.         |

### Pipeline DSL

| Example                                                                        | Focus                                               |
| ------------------------------------------------------------------------------ | --------------------------------------------------- |
| [`pipeline_dsl/pipeline_hello_world.py`](pipeline_dsl/pipeline_hello_world.py) | Minimal pipeline specification.                     |
| [`pipeline_dsl/pipeline.py`](pipeline_dsl/pipeline.py)                         | Pipeline metadata, graph export, and strict checks. |
| [`pipeline_dsl/pipeline_steps.py`](pipeline_dsl/pipeline_steps.py)             | Step decorator patterns.                            |
| [`pipeline_dsl/spec_plan_runner.py`](pipeline_dsl/spec_plan_runner.py)         | Spec, plan, and runner separation.                  |

### Data Platform

| Leaf                                                           | Focus                                                                            |
| -------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| [`data_platform/ingestion/`](data_platform/ingestion/)         | Connector and storage entrypoints.                                               |
| [`data_platform/cdc_pit/`](data_platform/cdc_pit/)             | CDC event normalization and point-in-time tables.                                |
| [`data_platform/fusion/`](data_platform/fusion/)               | Multi-source and multi-sink fusion.                                              |
| [`data_platform/quant/`](data_platform/quant/)                 | Quantitative market-data workflows.                                              |
| [`data_platform/governance/`](data_platform/governance/)       | Quality, lineage, catalog, compliance, and external governance profile examples. |
| [`data_platform/observability/`](data_platform/observability/) | Pipeline monitoring and hot-path health.                                         |
| [`data_platform/orchestration/`](data_platform/orchestration/) | Service orchestration examples.                                                  |
| [`data_platform/streaming/`](data_platform/streaming/)         | Micro-batch and stream-processing examples.                                      |
| [`data_platform/feature_store/`](data_platform/feature_store/) | Feature computation and serving reference pipeline.                              |
| [`data_platform/hot_path/`](data_platform/hot_path/)           | Hot-path reconciliation specs and orchestration projections.                     |

---

## More Navigation

- [`index.md`](index.md): concise example lookup by subject.
- [`reference.md`](reference.md): quick command and pattern reference.
- [`CONTRIBUTING.md`](CONTRIBUTING.md): rules for adding or moving examples.
