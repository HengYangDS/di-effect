# di-effect Examples

[`examples/`](./) is the repository capability proof surface. It resolves a governed subject to the
smallest public example entrypoint, then points to the proof command or local evidence boundary that
makes the example current. It is not a learning-stage tree, a solution catalog, a fixture dump, or a
runtime artifact bucket.

## Directory Contract

| Subject                            | Directory                          | Current role                                                                                                                                     |
| ---------------------------------- | ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| Core contracts                     | [`core/`](core/)                   | Shared kernel examples for dependency injection, `Result`, `Effect`, computation wrappers, provider patterns, and markers.                       |
| Pipeline DSL                       | [`pipeline_dsl/`](pipeline_dsl/)   | Capability authoring examples for `PipelineSpec`, step composition, graph checks, and Spec/Plan/Runner separation.                               |
| Data platform                      | [`data_platform/`](data_platform/) | Current LTS capability rail examples over pipeline lowering, transition packs, orchestration compilation, projection bundles, and evidence refs. |
| Private cross-example runtime code | [`_runtime/`](_runtime/)           | Shared helper wiring only; not a public example family and not a semantic owner.                                                                 |

Generated output, snapshots, test reports, caches, and local runtime data belong under repository
root `var/` buckets such as `var/artifacts/`, `var/data/`, `var/reports/`, `var/tmp/`, and
`var/evidence/`. [`examples/`](./) must contain authored examples and local narrative only.

The following roots are intentionally absent because they create a second owner or encode posture
instead of subject: `learning/`, `solutions/`, `fixtures/`, `_support/`, `production/`, and `var/`.

---

## Current Repo Shape Reflected Here

Repository packages are split into shared, system, and capability tracks. The examples mirror those
tracks without becoming a second architecture:

- `core/` exercises shared primitives owned by the shared kernel and contract packages.
- `pipeline_dsl/` shows the capability authoring shape used before data and orchestration lowering.
- `data_platform/` is the first current LTS capability reference path. It demonstrates the
  repo-owned chain before any provider, scheduler, metadata portal, warehouse, or model registry is
  treated as current support.

For data-platform examples, the current chain is:

```text
PipelineSpec
-> pipeline/query IR and CAS envelope
-> PipelinePlan
-> CompiledOrchestrationSource
-> OrchestrationProjectionBundle
-> TransitionPlan or transition profile
-> local state, advice, proof, evidence, Chronicle, and projection refs
```

The transition pack catalog is the current support lookup. It exposes one governance pack and three
capability packs:

| Pack                            | Rail       | Current support boundary                                                                 |
| ------------------------------- | ---------- | ---------------------------------------------------------------------------------------- |
| `governance`                    | governance | Observe/advise/apply planning with explicit local filesystem proof and evidence closure. |
| `data-pipeline`                 | capability | Pipeline capability planning over `PipelineSpec`, IR/CAS, and `TransitionPlan`.          |
| `orchestration-compiled-source` | capability | Runtime planning over `CompiledOrchestrationSource`.                                     |
| `orchestration-projection`      | capability | Runtime planning over provider projection bundles.                                       |

Provider execution, provider persistence, mutation, rollback, block mode, auto mode, target data
engines, target schedulers, metadata portals, lineage systems, and model registries are downstream
or target-design boundaries unless a separate tracked adapter and proof lane promotes them.

---

## Run

```bash
di-effect repo workflow examples --example examples.core.dependency_injection.injector_basics
di-effect repo workflow examples --example examples.pipeline_dsl.pipeline_hello_world
di-effect repo workflow data-platform examples
di-effect repo workflow data-platform golden-path
di-effect repo transition packs
di-effect repo transition readiness --rail capability --output summary
```

Run `di-effect repo workflow data-platform examples --include-e2e` only in an integration
environment with the optional e2e dependencies and services available.

Run the external governance fixture when the question is local observe/advise evidence for a
quant-like subject outside this repository:

```bash
di-effect repo governance external-run \
  --profile examples/data_platform/governance/external_runtime_profile/governance-profile.json \
  --filesystem-runtime \
  --output summary
```

---

## Catalog Proof Matrix

This generated matrix is derived from `EXAMPLE_CATALOG`. Update the catalog owner first, then
refresh this block.

<!-- DOC-AUTO: examples_proof_matrix:start -->

| Subject         | Leaf                   | Public entries | Proof kinds   | Workflow lanes                |
| --------------- | ---------------------- | -------------: | ------------- | ----------------------------- |
| `core`          | `dependency_injection` |              5 | `exit-code`   | `default`, `focused`          |
| `core`          | `results`              |              2 | `exit-code`   | `focused`                     |
| `core`          | `effects`              |              3 | `exit-code`   | `focused`                     |
| `core`          | `advanced`             |              3 | `exit-code`   | `focused`                     |
| `pipeline_dsl`  | `authoring`            |              3 | `exit-code`   | `default`, `focused`          |
| `pipeline_dsl`  | `runtime`              |              1 | `exit-code`   | `focused`                     |
| `data_platform` | `ingestion`            |              8 | `payload`     | `default`, `data-platform`    |
| `data_platform` | `cdc_pit`              |              2 | `payload`     | `data-platform`               |
| `data_platform` | `fusion`               |              3 | `payload`     | `data-platform`               |
| `data_platform` | `quant`                |              4 | `payload`     | `data-platform`, `opt-in e2e` |
| `data_platform` | `governance`           |              4 | `payload`     | `data-platform`               |
| `data_platform` | `observability`        |              2 | `payload`     | `data-platform`               |
| `data_platform` | `streaming`            |              1 | `payload`     | `data-platform`               |
| `data_platform` | `feature_store`        |              1 | `payload`     | `data-platform`               |
| `data_platform` | `orchestration`        |              2 | `exit-code`   | `default`, `data-platform`    |
| `data_platform` | `hot_path`             |              1 | `spec-source` | `spec source`                 |

<!-- /DOC-AUTO -->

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

| Leaf                                                           | Current role                                                                                 | Public proof kind                                 |
| -------------------------------------------------------------- | -------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| [`data_platform/ingestion/`](data_platform/ingestion/)         | Connector and storage entrypoints feeding pipeline specs.                                    | Payload runners.                                  |
| [`data_platform/cdc_pit/`](data_platform/cdc_pit/)             | CDC event normalization and point-in-time state.                                             | Payload runners.                                  |
| [`data_platform/fusion/`](data_platform/fusion/)               | Multi-source PIT alignment and multi-sink fanout.                                            | Payload runners.                                  |
| [`data_platform/quant/`](data_platform/quant/)                 | Quant-like current LTS reference workflows and orchestration projection sources.             | Payload runners plus opt-in e2e runner.           |
| [`data_platform/governance/`](data_platform/governance/)       | Quality, lineage, compliance, catalog metadata, and external observe/advise profile fixture. | Payload runners plus external profile fixture.    |
| [`data_platform/observability/`](data_platform/observability/) | Monitoring, watermarks, checkpoints, and hot-path health snapshots.                          | Payload runners.                                  |
| [`data_platform/orchestration/`](data_platform/orchestration/) | Service orchestration examples and compile-boundary documentation.                           | Exit-code local smoke runners.                    |
| [`data_platform/streaming/`](data_platform/streaming/)         | Micro-batch processing with PIT parity.                                                      | Payload runner.                                   |
| [`data_platform/feature_store/`](data_platform/feature_store/) | Feature computation, quality, serving payloads, and lineage snapshots.                       | Payload runner.                                   |
| [`data_platform/hot_path/`](data_platform/hot_path/)           | Hot-path specs compiled before Airflow and Dagster projection bundles.                       | Spec-source only; projection helpers are private. |

---

## More Navigation

- [`index.md`](index.md): concise example lookup by subject and public entrypoint.
- [`reference.md`](reference.md): command, pattern, and support-boundary reference.
- [`catalog-governance.md`](catalog-governance.md): catalog authority, closed issues, and follow-up
  plan.
- [`CONTRIBUTING.md`](CONTRIBUTING.md): rules for adding or moving examples.
