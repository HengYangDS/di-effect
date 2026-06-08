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

## Run

```bash
di-effect repo workflow examples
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

## Subject Map

Repository packages are split into shared, system, and capability tracks. The examples mirror those
tracks without becoming a second architecture:

### Core

`core/` exercises shared primitives owned by the shared kernel and contract packages.

### Pipeline DSL

`pipeline_dsl/` shows the capability authoring shape used before data and orchestration lowering.

### Data Platform

`data_platform/` is the first current LTS capability reference path. It demonstrates the repo-owned
chain before any provider, scheduler, metadata portal, warehouse, or model registry is treated as
current support.

For data-platform examples, the current chain remains:

```text
PipelineSpec
-> pipeline/query IR and CAS envelope
-> PipelinePlan
-> CompiledOrchestrationSource
-> OrchestrationProjectionBundle
-> TransitionPlan or transition profile
-> local state, advice, proof, evidence, Chronicle, and projection refs
```

Resolve current transition-pack support through `di-effect repo transition packs` and
`di-effect repo transition readiness`. Do not copy the pack inventory into this README; the command
surface is the current lookup boundary.

Provider execution, provider persistence, mutation, rollback, block mode, auto mode, target data
engines, target schedulers, metadata portals, lineage systems, and model registries remain
downstream or target-design boundaries unless a tracked adapter and proof lane promotes them.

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

## Navigation Boundary

- Use [`index.md`](index.md) for exact public entrypoint paths, modules, proof kinds, workflow lanes,
  and notebook authority links.
- Use leaf README files for local narrative context only; generated catalog projections remain the
  lookup source when narrative prose and catalog facts disagree.
- Use [`catalog-governance.md`](catalog-governance.md) for maintenance rules before adding, moving,
  or reclassifying examples.

---

## More Navigation

- [`index.md`](index.md): concise example lookup by subject and public entrypoint.
- [`reference.md`](reference.md): command, pattern, and support-boundary reference.
- [`catalog-governance.md`](catalog-governance.md): catalog authority, closed issues, and follow-up
  plan.
- [`CONTRIBUTING.md`](CONTRIBUTING.md): rules for adding or moving examples.
