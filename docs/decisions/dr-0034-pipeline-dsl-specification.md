---
subject: di-effect:decision:dr-0034
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py
    - ../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
decision_id: DR-0034
decision_status: accepted
owner: architecture-committee
date: 2026-01-26
decision_changed: 2026-02-11
record_reviewed: 2026-11-15
---

# DR-0034: Pipeline DSL Extension Contract

## Context

Enterprise data workflows need a minimal, deterministic pipeline DSL. It has to run locally and
export to several orchestrators without changing core semantics. One pipeline specification reduces
adapter drift and keeps application code small and testable.

The DSL must remain an extension: the core runtime contracts, Result, Effect, Computation and
Injector, stay unchanged. The pipeline spec must compile to core constructs and preserve strict
boundaries around error handling and observability.

The question is what the minimal, deterministic PipelineSpec contract is that supports local
execution and orchestrator export. Three invariants bound the answer:

- Graph separation: pipeline edges are not DI dependencies, and the two graphs stay distinct.
- Determinism: the same spec yields the same graph and the same export ordering.
- Extension only: the core runtime and its layers do not change.

The contract has to meet six functional requirements:

- An immutable spec: PipelineSpec and StepSpec are immutable and hash-stable.
- A metadata schema: metadata keys are dot-separated and lower-case. Validation reads the policy
  registry, is strict in CI, and at run time warns and preserves unknown keys. The
  [data platform appendix](../guides/data-platform/appendix.md) mirrors the registry.
- Validation profiles: validation applies a profile, base or governance, that defines the required
  metadata keys.
- Precedence: step metadata overrides pipeline metadata, and adapter defaults apply only where
  metadata is missing.
- A typed config boundary: external config is typed and comes through the adapters of
  [DR-0021](dr-0021-config-dsl-syntax-sugar.md); the core holds no custom parser.
- A compile target: compilation produces core
  [`Computation`](../../packages/di-effect-core/src/di_effect_core/computation/core.py) and
  `Injector` calls with explicit boundaries.

It rests on two assumptions:

- A step is a callable, a `Computation` or an
  [`Effect`](../../packages/di-effect-core/src/di_effect_core/runtime/effect.py) wrapper, with DI
  dependencies declared through explicit markers in type annotations.
- Orchestrators map pipeline edges, and DI resolution stays inside step execution.

Three non-goals follow: no proprietary DSL parser or config language in the core, no
orchestrator-specific runtime in the core, and no implicit async or parallelism in the sync core
path.

Other owners set the constraints, and this record refers to them without restating them:

- Compatibility: Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14.
  The [package manifest](../../packages/di-effect-data/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
- Typing portability: typing names come from the standard library. Runtime backport wrappers are
  retired ([DR-0008](dr-0008-backports-integration.md)), and a typing backport may return only after
  a new ruling on Python portability.
- Project standard: simple value objects use
  [`attrs.frozen`](https://www.attrs.org/en/stable/api.html), never dataclasses.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the engineering conventions.
- Dependency versions and markers: the package manifest owns them.
- Core boundary: the semantics of [DR-0002](dr-0002-effect-five-layer.md),
  [DR-0023](dr-0023-result-type-definition.md) and [DR-0028](dr-0028-error-channel-policy.md) stay
  unchanged.
- Config boundary: config adapters follow [DR-0021](dr-0021-config-dsl-syntax-sugar.md), and the
  core holds no custom parser.
- Dependency identity: named dependencies use `NameKey` and `Path`
  ([DR-0030](dr-0030-dependency-key-policy.md)).
- Metadata single source of truth: the
  [policy registry](../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml)
  holds the approved metadata keys. The
  [data platform appendix](../guides/data-platform/appendix.md) is the documentation mirror, and
  this record with
  [DR-0035](dr-0035-orchestration-adapter-contract.md) defines the validation profiles and the
  precedence.
- Metadata exports: machine-readable JSON exports are optional, owned by the extension, and derived
  from the policy registry.

## Decision

The extension defines an immutable PipelineSpec and StepSpec contract with an explicit metadata
schema and graph separation, and it compiles to core `Computation` and `Injector` calls.

Each invariant has one guarantee:

| Invariant        | How the design guarantees it                                  |
| ---------------- | ------------------------------------------------------------- |
| Graph separation | Pipeline edges are explicit and distinct from DI dependencies |
| Determinism      | Stable ordering and immutable spec objects                    |
| Extension only   | No core runtime change; the spec compiles to the core         |

Each component maps to one data structure:

| Component    | Data structure                     | Reason                                  |
| ------------ | ---------------------------------- | --------------------------------------- |
| StepSpec     | `attrs.frozen`                     | Immutable step definition               |
| PipelineSpec | `attrs.frozen`                     | Immutable pipeline definition           |
| Metadata     | `MapBackend` from string to object | Policy and integration hooks, immutable |
| Edges        | a tuple of string pairs            | Pipeline graph, not the DI graph        |

Seven rules follow for the spec:

- Metadata keys are dot-separated and lower-case.
- Unknown keys are preserved for forward compatibility.
- Builders normalize steps and edges into tuples and metadata into a `MapBackend`, for hash
  stability.
- `PipelineSpec` infers edges from inputs and outputs and merges them with the explicit edges. When
  nothing can be inferred and no edge is given, the builders fall back to linear chaining.
- The builder edge helpers accept step references, a callable or a `StepSpec`, and register the
  referenced steps so they are not duplicated.
- The step function may be a callable, a `Computation` or an `Effect`, and the builders normalize it
  to a `Computation` for local execution.
- Metadata validation is strict in CI, and at run time it warns and preserves unknown keys.

The contract clarifies five points:

- Profile selection: the caller supplies the validation profile, from CI configuration or from the
  adapter. `PipelineSpec` does not infer governance or base.
- Strictness: CI validates strictly, and the run time warns and preserves unknown keys.
- Precedence: step metadata overrides pipeline metadata key by key. A value replaces the earlier
  value, with no deep merge.
- Deterministic ordering: the spec builders preserve tuple order, and an adapter or exporter must
  use a deterministic order with a stable tie-breaker, such as the step name, when several valid
  orders exist.
- Runtime semantics: steps execute through `Injector` or `AsyncInjector`. Result carries business
  failures and an exception carries a platform failure. An adapter must not reclassify that
  boundary.

Extension packages maintain the approved metadata namespaces, for example `quality.*`, `lineage.*`,
`governance.*`, `audit.*`, `ownership.*`, `partition.*`, `backfill.*`, `resource.*`, `sla.*`,
`schema.*`, `catalog.*`, `obs.*`, `cache.*`, `trigger.*`, `source.*`, `sink.*`, `sql.*`, `ddb.*`,
`lifecycle.*` and `release.*`. Four rules govern the registry:

- The policy registry is the single source of truth for metadata keys. The CI policy-registry lint
  is strict, and the run time warns and preserves unknown keys.
- The [data platform appendix](../guides/data-platform/appendix.md) mirrors the registry, is
  generated, and must not be edited by hand.
- A registry update is additive, and a breaking change needs a new major version of the extension.
- An extension package may export a machine-readable JSON snapshot for tooling. The export is
  derived from the registry and is never edited by hand.

The formats have fixed roles:

- TOML holds the policy registry as the single source of truth. It is human-readable, allows
  comments, and is versioned as data and validated in CI.
- Markdown holds the mirror. It is friendly to documentation and is reviewed beside the records, and
  it is generated from the registry.
- JSON serves the optional export. It is deterministic but unfriendly to author by hand, because it
  allows no comments and is verbose, so it stays a derived export.
- YAML stays acceptable for environment overrides through
  [DR-0021](dr-0021-config-dsl-syntax-sugar.md). It never holds the policy registry.

The standardized PipelineSpec won over orchestrator-specific DSLs on spec determinism, portable
tests and minimal application code. Its costs are disciplined adapters and validation gates. An
orchestrator-specific DSL ships quickly for one orchestrator but fragments policy handling and
guarantees no parity.

## Alternatives Rejected

The record weighed two other forms and adopted neither:

| Option                   | Assessment                  | Conclusion  |
| ------------------------ | --------------------------- | ----------- |
| Orchestrator-native DSLs | Fragmented and non-portable | Not adopted |
| Config-only pipelines    | Less type safety            | Not adopted |

The assessment column is the whole reason the record gives for each.

## Consequences and Boundary

The decision has three advantages:

- Minimal application code: a step is a simple function with DI annotations.
- Spec determinism: stable step and edge ordering gives reproducible orchestration.
- Testable: a local `Injector` run mirrors orchestrator execution.

It carries two risks:

| Risk            | Impact                | Level  | Mitigation                               |
| --------------- | --------------------- | ------ | ---------------------------------------- |
| Metadata sprawl | Inconsistent policies | Medium | Policy registry lint and key conventions |
| Adapter drift   | Export mismatch       | Medium | Parity tests and a stable contract       |

The record sets no performance check yet. Targets belong to the implementation stage.

The record sets three acceptance conditions for the implementation stage. The
[adapters guide](../guides/data-platform/adapters.md) holds the canonical acceptance checklist.

1. Determinism tests for spec build and compile pass, and export ordering is stable.
2. Local `Injector` parity checks pass for representative pipelines. Adapter parity gating belongs
   to [DR-0035](dr-0035-orchestration-adapter-contract.md).
3. The policy registry lint passes in CI, strictly, and at run time the code warns and preserves
   unknown keys.

The boundary of the record:

- It defines the extension-level PipelineSpec and StepSpec contract only. Core runtime semantics do
  not change, and no orchestration runtime enters the core.
- It applies to [di-effect-data](../../packages/di-effect-data/README.md), to the pipeline DSL.
- Pipeline edges are distinct from DI dependencies, and compilation targets core `Computation` and
  `Injector`.
- The DSL is configuration expressed as code: start from the invariants, then the constraints, then
  the design.
- A proprietary DSL parser or config language in the core, an orchestrator-specific runtime in the
  core, and implicit async or parallelism in the sync core path are out of scope.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the performance targets.

## Evidence and Revisit

The code owns the contract: `StepSpec` and `PipelineSpec` in
[`pipeline/spec/core.py`](../../packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py),
the builders in
[`pipeline/dsl/builder.py`](../../packages/di-effect-data/src/di_effect_data/pipeline/dsl/builder.py)
and
[`pipeline/dsl/steps.py`](../../packages/di-effect-data/src/di_effect_data/pipeline/dsl/steps.py),
the metadata merge in
[`metadata/merge.py`](../../packages/di-effect-data/src/di_effect_data/metadata/merge.py), the
metadata validation in
[`metadata/validation/workflow.py`](../../packages/di-effect-data/src/di_effect_data/metadata/validation/workflow.py),
and the policy registry in
[`pkgdata/policy/registry.toml`](../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml).

Checked on 2026-11-15, these parts of the decision hold in the code:

- A probe gave one step the output `t` and another step the input `t`, and handed the consuming
  step to `PipelineBuilder` first. The built spec held one edge, from the producing step to the
  consuming step. Two steps without inputs or outputs fell back to the linear chain in the order
  given.
- `StepSpec` and `PipelineSpec` are `attrs.frozen` classes. Assigning to a step name raises
  `FrozenInstanceError`. Two specs built from the same content are equal and hash equal, and two
  builds gave the same edges and the same step order.
- `merge_metadata` applies defaults first, then pipeline metadata, then step metadata, so a step
  key overrides a pipeline key and both override a default. The probe confirmed each layer, and
  an unregistered key stayed in the merged metadata.
- The policy registry declares the profile `base` with no required key and the profile
  `governance` with `audit.sink` and `ownership.team`. It holds 171 key entries, 97 scoped to a
  pipeline and 74 to a step. Every key is lower-case and dot-separated, and every namespace this
  record names has at least one key.
- The probe gave these issue levels without `strict`. An unregistered key gives `warning`, and
  `assert_valid` passes. A malformed key, a registered key used in the wrong scope and a value of
  the wrong type each give `error`. With `strict` an unregistered key gives `error`, and
  `assert_valid` raises `ValueError`.
- `PipelineSpec.validate` and `assert_valid` take `strict` with a default of `False` and `profile`
  with a default of `base`, and the plan compiler in
  [`pipeline/plan/compiler.py`](../../packages/di-effect-data/src/di_effect_data/pipeline/plan/compiler.py)
  passes both through. The caller supplies the profile, and `PipelineSpec` infers nothing.
- An explicit edge that the inputs and outputs already imply is merged, and it is also reported
  under the key `edges.redundant`: `warning` without `strict`, `error` with it.
- The DI dependencies of a step are in `StepSpec.deps`, which the spec infers from the
  `Computation.dep` mapping of the step function when the caller passes none. They are not pipeline
  edges, and `di-effect-data` holds no parser for the dependency markers.
- The spec reaches the core. `StepSpec.to_computation` returns a `Computation`, and
  `PipelineRunner.run_plan` runs each step through `Injector.run`. 94 files under
  `packages/di-effect-data/src` import `di_effect_core`, and no file under
  `packages/di-effect-core/src` imports `di_effect_data`.
- No orchestrator runtime sits in the core. Two core modules name Airflow, Dagster, Prefect and
  DolphinScheduler:
  [`optional/_catalog/ids.py`](../../packages/di-effect-core/src/di_effect_core/optional/_catalog/ids.py)
  holds their package identifiers, and `optional/_catalog/packages.py` holds a descriptor for each
  with its import name and version floor.
- Both classes carry more fields than the record names. `StepSpec` also has `deps`, `retries`,
  `timeout_s`, `tags` and `run_context`. `PipelineSpec` also has `run_context`, `schedule`, `mode`,
  `owner` and `tags`.

Checked on the same day, the code differs from the decision in five ways. None is repaired here.

- The governance profile demands nothing when the metadata is empty. `validate_metadata` returns
  before the profile check if the mapping is empty. In the probe a pipeline without metadata
  passed `validate` with `strict` and the profile `governance` with no issue. With one unrelated
  key present, the same call reported `audit.sink` and `ownership.team` as missing: `error` with
  `strict`, `warning` without it.
- No check named a policy-registry lint exists, so the third acceptance condition has no check of
  that name. `noxfile.py` defines the sessions `tests`, `coverage`, `services`, `types`, `deps`,
  `audit`, `imports`, `lint` and `fix`, and `lint` runs Ruff. A search of the tracked tree outside
  `docs` and `openspec` for such a lint prints one line, a sentence in `resources/README.md`.
  Strictness is the default of the caller: `validate`, `assert_valid`, `compile_spec`,
  `compile_pipeline`, `validate_spec` and `run_pipeline_locally` default to `strict=False`, and
  the orchestration compile step in `runtime/compilation.py` defaults to `strict=True`. Tests
  stand in for the lint and were not run for this review:
  [`test_catalog.py`](../../tests/unit/di_effect_data/metadata/registry/test_catalog.py) loads the
  registry and rejects invalid shapes and keys, and
  [`test_pipeline_properties.py`](../../tests/property/di_effect_data/test_pipeline_properties.py)
  calls `validate` with `strict`.
- The documentation mirror is not shown to be generated, and it was not complete. A search of the
  tracked tree outside `docs` for the title of the mirror section or for its marker prints
  `CHANGELOG.md` only, and the same search at the commit before the tooling distribution left
  (`85d392a43`, 2026-11-14) prints the same. Three registry keys occurred nowhere in the page:
  `pipeline.ir.hash`, `query.ir.logical.hash` and `query.ir.physical.hash`. The page was rewritten
  from the registry by hand on 2026-11-15 and names all 171 keys since; no generator exists, so
  the ruling that the mirror is generated is still not met.
- The JSON export beside the registry, `pkgdata/policy/registry.json`, held 168 keys and lacked
  the same three. It was last changed on 2026-05-10 (`e3c67115f`), and the registry on 2026-05-22
  (`49aef2510`). Nothing read it, and it was removed on 2026-11-15 (`7a8ef9e31`).
- The builder does not preserve the order of edges. `PipelineBuilder.build` sorts them, and
  `PipelineSpec` sorts them whenever it infers an edge. In the probe the builder returned two
  explicit edges in sorted order, and a spec built directly kept the given order in `edges` and
  sorted only in `deterministic_edges`. Both kept the given step order.

The original Appendix carried a `StepSpec` and `PipelineSpec` sketch. It copied the two classes,
and the kept classes have more fields and converters, so the sketch was dropped and the paths
above name the classes.

Related records: [DR-0002](dr-0002-effect-five-layer.md) for the effect architecture,
[DR-0008](dr-0008-backports-integration.md) for the retired backports,
[DR-0020](dr-0020-enterprise-architecture.md) for the ecosystem layout,
[DR-0021](dr-0021-config-dsl-syntax-sugar.md) for the config adapter,
[DR-0023](dr-0023-result-type-definition.md) for the Result type,
[DR-0028](dr-0028-error-channel-policy.md) for the error channel,
[DR-0030](dr-0030-dependency-key-policy.md) for dependency keys and
[DR-0035](dr-0035-orchestration-adapter-contract.md) for the orchestration adapter contract.

Revisit if equivalent PipelineSpec inputs produce different graphs or plan identities, unknown
metadata is discarded, or a provider mutates the immutable specification.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P1. The record changed
as follows:

| Version | Date       | Class    | Change                                                                        |
| ------- | ---------- | -------- | ----------------------------------------------------------------------------- |
| 1.2     | 2026-02-11 | Amended  | Allow StepSpec fn to accept Computation/Effect wrappers                       |
| 1.1     | 2026-02-03 | Amended  | Allow edge inference from inputs/outputs and step references in builder edges |
| 1.0     | 2026-01-26 | Accepted | Initial version                                                               |
