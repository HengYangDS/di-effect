# di-effect Examples

[`examples/`](.) is the repository capability proof surface. It resolves a governed subject to the
smallest public example entrypoint, then points to the proof command or local evidence boundary that
makes the example current. It is not a learning-stage tree, a solution catalog, a fixture dump, or a
runtime artifact bucket.

## Directory Contract

| Subject                            | Directory                         | Current role                                                                                                                          |
| ---------------------------------- | --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| Core contracts                     | [`core/`](core)                   | Shared kernel examples for dependency injection, `Result`, `Effect`, computation wrappers, provider patterns, and markers.            |
| Pipeline DSL                       | [`pipeline_dsl/`](pipeline_dsl)   | Capability authoring examples for `PipelineSpec`, step composition, graph checks, and Spec/Plan/Runner separation.                    |
| Data platform                      | [`data_platform/`](data_platform) | Current LTS capability rail examples over pipeline lowering, orchestration compilation, projection bundles, and stack code locations. |
| Private cross-example runtime code | [`_runtime/`](_runtime)           | Shared helper wiring only; not a public example family and not a semantic owner.                                                      |

Generated output, test reports, caches, and local runtime data belong under the repository root
`build/`: `build/runtime/tool-cache/`, `build/runtime/work/`, `build/evidence/`, and
`build/artifacts/`. [`examples/`](.) must contain authored examples and local narrative only.

The following roots are intentionally absent because they create a second owner or encode posture
instead of subject: `learning/`, `solutions/`, `fixtures/`, `_support/`, `production/`, and `var/`.

---

## Run

Every public example is a module with a `main()` and a `__main__` guard. Run one from the repository
root with the installed packages on the path:

```bash
python -m examples.core.dependency_injection.injector_basics
python -m examples.data_platform.cdc_pit.cdc_to_pit
```

[`example_catalog.py`](example_catalog.py) lists every public example with its subject, proof kind
and workflow lane; [`index.md`](index.md) renders that catalog. The tests under
`tests/unit/examples` and `tests/integration/examples` run the catalog: every example that needs no
service runs through its module form and must exit 0, and the payload examples are checked in
process.

Run the opt-in e2e scenario (`examples.data_platform.quant.daily_factor_pipeline`) only in an
integration environment with the optional e2e dependencies and services available.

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
-> stack code locations under data_platform/stacks/ and local artifacts under build/
```

The repository tooling that planned transition packs and wrote governance evidence left the
repository; the chain now ends at the projection bundles and the stack code locations that load
them.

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
| `data_platform` | `quant`                |              5 | `payload`     | `data-platform`, `opt-in e2e` |
| `data_platform` | `governance`           |              3 | `payload`     | `data-platform`               |
| `data_platform` | `observability`        |              2 | `payload`     | `data-platform`               |
| `data_platform` | `streaming`            |              1 | `payload`     | `data-platform`               |
| `data_platform` | `feature_store`        |              1 | `payload`     | `data-platform`               |
| `data_platform` | `orchestration`        |              2 | `exit-code`   | `default`, `data-platform`    |
| `data_platform` | `hot_path`             |              1 | `spec-source` | `spec source`                 |
| `data_platform` | `archive`              |              1 | `spec-source` | `spec source`                 |
| `data_platform` | `lakehouse`            |              1 | `spec-source` | `spec source`                 |
| `data_platform` | `research`             |              1 | `spec-source` | `spec source`                 |
| `data_platform` | `compare`              |              1 | `spec-source` | `spec source`                 |

<!-- /DOC-AUTO -->

---

## Navigation Boundary

- Use [`index.md`](index.md) for exact public entrypoint paths, modules, proof kinds, workflow
  lanes, and notebook authority links.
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
