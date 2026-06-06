# Data Platform Examples

`data_platform/` is the single examples owner for data-platform capabilities. It is the current LTS
proof surface for repo-owned pipeline semantics, transition-pack planning, orchestration
compilation, projection bundles, governance profiles, observability payloads, and local evidence
refs.

It does not claim current execution support for provider schedulers, provider persistence, mutation,
rollback, target data engines, metadata portals, lineage systems, model registries, or production
platform centers. Those remain downstream or target-design boundaries until tracked adapters and
proof lanes promote them.

## Current Capability Chain

The examples under this directory should be read as one lowering path, not as separate product
claims:

```text
ingestion / CDC-PIT / fusion / quant / streaming / feature-store examples
-> PipelineSpec
-> pipeline/query IR and CAS envelope
-> PipelinePlan
-> CompiledOrchestrationSource
-> OrchestrationProjectionBundle
-> TransitionPlan or transition profile
-> local state, advice, proof, evidence, Chronicle, and projection refs
```

Orchestrator-facing examples must compile the repo-owned source before any adapter projection:

```python
compile_orchestration_source(...)
```

Projection bundles prove provider payload shape; they do not execute Airflow, Dagster, Prefect,
DolphinScheduler, target warehouses, target schedulers, or metadata portals.

---

## Current LTS Packs

Use `di-effect repo transition packs` as the discovery surface for current support:

| Pack                            | Contract focus                                  | Examples that make it concrete                                                                                                                                 |
| ------------------------------- | ----------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `governance`                    | Governance subject planning and local evidence. | [`governance/external_runtime_profile/`](governance/external_runtime_profile/)                                                                                 |
| `data-pipeline`                 | `PipelineSpec`, pipeline IR/CAS, and plans.     | [`cdc_pit/`](cdc_pit/), [`fusion/`](fusion/), [`quant/`](quant/), [`hot_path/`](hot_path/)                                                                     |
| `orchestration-compiled-source` | `CompiledOrchestrationSource` runtime planning. | [`quant/_daily_factor_pipeline/_orchestration.py`](quant/_daily_factor_pipeline/_orchestration.py), [`hot_path/_orchestration.py`](hot_path/_orchestration.py) |
| `orchestration-projection`      | Provider projection bundle runtime planning.    | [`quant/_daily_factor_pipeline/_projections.py`](quant/_daily_factor_pipeline/_projections.py), [`hot_path/_projections.py`](hot_path/_projections.py)         |

Current support is profile-driven planning plus explicit local observe/advise/apply proof and
evidence closure through the filesystem runtime. Evidence and generated artifacts route to root
`var/`; authored examples stay here.

---

## Proof Kinds

The catalog assigns every public data-platform path one proof kind:

- Payload runners return `dict[str, object]` and are part of the default data-platform examples
  workflow.
- Exit-code runners return `int` and provide local smoke proof for service-style examples.
- The e2e runner returns `dict[str, object]` but only runs behind `--include-e2e`.
- Spec sources expose builders such as `build_*_spec(...)` and do not define `main()`.

---

## Leaves

| Leaf                               | Current role                                                                                 | Default proof                                     |
| ---------------------------------- | -------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| [`ingestion/`](ingestion/)         | Source connector and storage entrypoints feeding pipeline specs.                             | Payload runners.                                  |
| [`cdc_pit/`](cdc_pit/)             | CDC event normalization, checkpoints, watermarks, and point-in-time state.                   | Payload runners.                                  |
| [`fusion/`](fusion/)               | Multi-source PIT alignment and multi-sink fanout.                                            | Payload runners.                                  |
| [`quant/`](quant/)                 | Quant-like current LTS reference workflows, compiled orchestration, and projection bundles.  | Payload runners plus opt-in e2e runner.           |
| [`governance/`](governance/)       | Quality, lineage, compliance, catalog metadata, and external observe/advise profile fixture. | Payload runners plus external profile fixture.    |
| [`observability/`](observability/) | Monitoring, health snapshots, watermarks, and hot-path data-map checks.                      | Payload runners.                                  |
| [`orchestration/`](orchestration/) | DI-backed service orchestration examples and compile-boundary guidance.                      | Exit-code local smoke runners.                    |
| [`streaming/`](streaming/)         | Micro-batch processing with PIT parity and monitoring payloads.                              | Payload runner.                                   |
| [`feature_store/`](feature_store/) | Feature computation, quality checks, serving payloads, and lineage snapshots.                | Payload runner.                                   |
| [`hot_path/`](hot_path/)           | Hot-path specs compiled before Airflow and Dagster projection bundles.                       | Spec-source only; projection helpers are private. |

`_runtime/` contains shared data-platform helper code. It is private support for these leaves, not a
public example family.

---

## Proof Commands

```bash
di-effect repo workflow data-platform examples
di-effect repo workflow data-platform golden-path
di-effect repo transition packs
di-effect repo transition readiness --rail capability --output summary
di-effect repo transition profile-template --scenario quant-data-platform --output json
```

Use `di-effect repo workflow data-platform examples --include-e2e` only in an integration
environment with the optional e2e dependencies and services available.

Run the external governance profile when validating observe/advise behavior over a non-repo project
shape:

```bash
di-effect repo governance external-run \
  --profile examples/data_platform/governance/external_runtime_profile/governance-profile.json \
  --filesystem-runtime \
  --output summary
```
