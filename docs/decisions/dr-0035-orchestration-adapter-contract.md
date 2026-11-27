---
subject: di-effect:decision:dr-0035
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-orchestration/src/di_effect_orchestration/contracts/adapters.py
    - ../../packages/di-effect-orchestration/src/di_effect_orchestration/runtime/compilation.py
decision_id: DR-0035
decision_status: accepted
owner: architecture-committee
date: 2026-01-26
decision_changed: 2026-04-19
record_reviewed: 2026-11-15
---

# DR-0035: Orchestration Adapter Contract

## Context

Several orchestrators have to be supported without changing core runtime semantics or forcing heavy
dependencies into the core. A stable adapter contract prevents drift, keeps exports deterministic and
preserves local execution parity for testability and small application code.

The pipeline DSL ([DR-0034](dr-0034-pipeline-dsl-specification.md)) defines an orchestrator-neutral
spec. This record defines how an adapter translates that spec into orchestrator-native constructs
while preserving error boundaries, observability and dependency resolution inside task execution.

The question is what the minimal, deterministic orchestration adapter contract is that preserves core
semantics while enabling exports to several orchestrators. Three invariants bound the answer:

- Determinism: the same PipelineSpec yields the same adapter export ordering and the same
  identifiers.
- Parity: a local Injector execution and an orchestrator export preserve the same dependency and
  error semantics.
- Extension only: no orchestration runtime and no vendor dependency in the core.

The contract has to meet these functional requirements:

- Policy precedence: step metadata overrides pipeline metadata, and adapter defaults apply only where
  metadata is missing.
- Conflict resolution: conflicts follow deterministic rules, for example concurrency and timeouts
  take the lower bound.
- Metadata preservation: validation is strict in CI, and at run time the code warns and preserves
  unknown keys.
- Audit and ownership: `audit.*` and `ownership.*` metadata are preserved and exported unchanged
  when present.
- Validation profile: adapters enforce the [DR-0034](dr-0034-pipeline-dsl-specification.md) profile in
  CI, base or governance, and governance requires `audit.sink` and `ownership.team`.
- Profile selection: adapters accept a validation profile, base by default, and CI can override it to
  governance.
- Runtime context normalization: `run_id`, `task_id`, `schedule_time`, `attempt` and
  `upstream_tasks` are standardized.
- Hook emission: adapters emit core hook payloads for observability.
- Optional dependencies: orchestrator SDKs load lazily and are gated by the optional dependency
  policy.
- Event run keys: for an event-triggered run, an adapter derives a deterministic run key from
  `event.id` plus an optional partition when one is given.

It rests on three assumptions:

- PipelineSpec and StepSpec are immutable and serve as adapter inputs.
- The orchestrator runtimes own scheduling and retries, and adapters map policy keys only.
- An adapter is configured with a validation profile, base or governance, for CI enforcement.

Three non-goals follow: no orchestration runtime inside the core, no custom config parser or DSL
language in the core, and no change to the core semantics of Effect, Result, Computation or Injector.

Other owners set the constraints, and this record refers to them without restating them:

- Compatibility: Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14.
  The [package manifest](../../packages/di-effect-orchestration/pyproject.toml) declares the range
  under `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three
  interpreters.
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
- Optional dependencies: [DR-0025](dr-0025-optional-dependencies.md) governs them; adapters are
  lazy and degrade gracefully.

## Decision

The orchestration adapter contract is a Protocol plus one canonical adapter-facing compilation
step. That step consumes the [DR-0034 pipeline spec](dr-0034-pipeline-dsl-specification.md), and
only then does an adapter project the shared plan into orchestrator-native artifacts, with
deterministic ordering, explicit policy precedence and parity tests.

Each invariant has one guarantee:

| Invariant      | How the design guarantees it                                                                                                          |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| Determinism    | Stable ordering and deterministic export identifiers                                                                                  |
| Parity         | Adapter parity tests against local [`Injector`](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py) execution |
| Extension only | Adapters live in the extension; the core stays unchanged                                                                              |

Each component maps to one data structure:

| Component                   | Data structure                  | Reason                                                                                              |
| --------------------------- | ------------------------------- | --------------------------------------------------------------------------------------------------- |
| OrchestrationAdapter        | a Protocol                      | A small, testable adapter surface                                                                   |
| CompiledOrchestrationPlan   | `attrs.frozen`                  | Compile the shared trigger, lineage, governance, context and task semantics once                    |
| CompiledOrchestrationSource | `attrs.frozen`                  | A reusable adapter input that keeps the validated executable task bindings beside one compiled plan |
| AdapterContext              | `attrs.frozen`                  | An immutable runtime context                                                                        |
| ExportArtifact              | a mapping from string to object | An orchestrator-neutral export summary                                                              |
| ValidationProfile           | a string                        | The CI enforcement profile, base or governance                                                      |

Fourteen rules follow:

- Adapters must not mutate the pipeline spec.
- Adapter logic enforces policy precedence, not the core.
- Metadata key validation reads the
  [policy registry](../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml)
  as its single source of truth. The CI policy-registry lint is strict, and at run time the code
  warns and preserves unknown keys. The
  [data platform appendix](../guides/data-platform/appendix.md) is the documentation mirror, and
  an optional JSON export is derived from the registry.
- Audit and ownership metadata pass through unchanged, so governance and service-level auditing
  work.
- The governance profile requires `audit.sink` and `ownership.team` in CI.
- The default validation profile is base, and an adapter or the CI configuration enables
  governance when it is required.
- `AdapterContext` normalizes `run_id`, `task_id`, `schedule_time`, `attempt` and `upstream_tasks`.
- The canonical orchestration plan owns `order`, `edges`, `roots`, the trigger classification, the
  governance payloads, the lineage or asset bindings, the normalized context and the resolved task
  policy envelopes before any provider projection runs.
- The public compiled runtime surface is split by concern:
  `runtime.compiled.artifacts` holds `CompiledAssetBinding` and `CompiledOrchestrationTrigger`,
  `runtime.compiled.plan` holds `CompiledOrchestrationTask` and `CompiledOrchestrationPlan`, and
  `runtime.compiled.source` holds `CompiledOrchestrationSource`.
- `build_export_payload` is adapter-internal. External callers should use
  `compile_orchestration_source`, `build_projection_bundle` or a concrete platform adapter rather
  than assembling export payloads directly.
- An event-triggered export derives a deterministic run key from `event.id` plus an optional
  partition.
- Airflow, Dagster, Prefect and DolphinScheduler each own provider-native projection only: an
  Airflow DAG or asset-aware scheduling, a Dagster job or `Definitions`, a Prefect flow or
  deployment, and a DolphinScheduler process-definition or API payload export.
- Tool-facing provider objects must be built through the adapter projection path from an explicit
  precompiled source, including when a projection bundle is used. A platform `export` is
  projection-only and must not accept raw-spec exports or script-local graph compilers as
  alternate semantic owners.
- Profile selection is explicit in this order: the adapter configuration, then the CI
  configuration, then base.

The contract clarifies seven points:

- Strictness: CI validates strictly, and the run time warns and preserves unknown keys.
- Parity: parity means identical Result and exception boundaries, identical dependency resolution
  order and identical metadata mapping between a local Injector run and an adapter export.
- Deterministic export ordering: export ordering must be stable. Where several valid orders exist,
  use deterministic tie-breakers, such as the step name and the edge order.
- Runtime context: `AdapterContext` values are normalized to stable strings, an ISO-8601 timestamp
  for example, and must not be invented when missing.
- Conflict rules: conflict resolution follows the Policy Conflict Resolution section of the
  [data platform appendix](../guides/data-platform/appendix.md), and adapters must not invent new
  precedence. Step metadata overrides pipeline metadata for the same key, adapter defaults apply
  only when metadata is missing, and conflicts are resolved deterministically: the lower of two
  limits wins, and incompatible triggers fail fast.
- Projection boundary: an external orchestrator owns control-plane artifacts only. A durable
  repository runtime transition stays outside this record, with the worker shell.
- Placement: this record applies when the repository compiles a `PipelineSpec` into
  provider-native DAG, asset or deployment artifacts. Airflow, Dagster, Prefect and
  DolphinScheduler stay inside this adapter family. The record named Temporal as the durable
  execution shell for the transitions of the repository kernel, and for that reason placed it
  outside its primary boundary. A future Argo Workflows adoption would be judged as a worker or
  execution-shell replacement over the same execution IR and Chronicle seam, not as another
  adapter under this contract.

Each invariant leads to one part of the design. Determinism gives stable export ordering and
identifiers, parity gives parity tests against local Injector behavior, and extension only puts the
adapter package outside the core.

A provider-specific adapter ships quickly for one orchestrator, but it drifts, handles policy
inconsistently and guarantees no parity. The standardized contract won on deterministic export
ordering, consistent policy mapping and portable tests, at the price of adapter discipline and an
upfront contract definition.

The adapter translates a PipelineSpec into orchestrator-native objects, and the core stays the
only runtime engine. The [appendix](dr-0035-orchestration-adapter-contract/appendix.md) holds the
decision tree and the boundary diagram.

## Alternatives Rejected

The record weighed two other forms and adopted neither:

| Option                            | Assessment               | Conclusion  |
| --------------------------------- | ------------------------ | ----------- |
| Per-orchestrator ad hoc contracts | Fast but inconsistent    | Not adopted |
| Core-owned orchestration runtime  | Violates core minimality | Not adopted |

The assessment column is the whole reason the record gives for each.

## Consequences and Boundary

The decision has three advantages:

- Deterministic export ordering: reproducible adapter output and stable identifiers.
- Testability: parity tests keep local Injector behavior equal to orchestration runs.
- Minimal application code: application steps stay simple functions with DI annotations.

It carries three risks:

| Risk             | Impact                                      | Level  | Mitigation                                 |
| ---------------- | ------------------------------------------- | ------ | ------------------------------------------ |
| Adapter drift    | Inconsistent semantics across orchestrators | Medium | Contract tests and parity suites           |
| Policy mismatch  | Unexpected runtime behavior                 | Medium | Explicit precedence and conflict rules     |
| Vendor API churn | Adapter breakage                            | Medium | Versioned adapters and compatibility tests |

The record sets no performance check yet. Targets belong to the implementation stage.

The record sets six acceptance conditions for the implementation stage. The
[adapters guide](../guides/data-platform/adapters.md) holds the canonical acceptance checklist.

1. Deterministic export ordering tests pass for at least one orchestrator adapter.
2. Parity tests pass, local Injector against orchestrator export.
3. Metadata validation runs in CI in strict mode, and at run time the code warns and preserves
   unknown keys.
4. The governance profile in CI requires `audit.sink` and `ownership.team`.
5. The policy registry lint passes; the runbook registry of the time listed it as SSOT-11.
6. An event-triggered export uses a deterministic run key derived from `event.id` plus an optional
   partition.

The boundary of the record:

- It defines the extension-level orchestration adapter contract only. Core runtime semantics and
  layers stay unchanged.
- It applies to [di-effect-orchestration](../../packages/di-effect-orchestration/README.md), to the
  orchestration adapters.
- Orchestrator dependencies are optional and lazy, and adapters must degrade gracefully when a
  dependency is missing ([DR-0025](dr-0025-optional-dependencies.md)).
- The record stops before durable repository-runtime execution. Unattended execution of the
  repository kernel uses a worker-fabric decision, not an adapter decision. The record wrote that
  Temporal owned the durable execution shell in the repository of its time, while adapter-based
  orchestrators remained export targets for capability workloads.
- Start from the invariants and the constraints, then map the adapter rules. Keep the core
  unchanged and the adapters deterministic.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the performance targets.

## Evidence and Revisit

The code owns the surfaces: `OrchestrationAdapter` and `AdapterManifest` in
[`contracts/adapters.py`](../../packages/di-effect-orchestration/src/di_effect_orchestration/contracts/adapters.py),
`compile_orchestration_plan` and `compile_orchestration_source` in
[`runtime/compilation.py`](../../packages/di-effect-orchestration/src/di_effect_orchestration/runtime/compilation.py),
`build_projection_bundle` in `runtime/projection_bundle.py`, `build_export_payload` in
`runtime/export.py`, the compiled classes in `runtime/compiled/`, and `AdapterContext` in
[`di_effect_data/runtime/context.py`](../../packages/di-effect-data/src/di_effect_data/runtime/context.py).

Checked on 2026-11-15, these parts of the decision hold in the code:

- `OrchestrationAdapter` is a Protocol with `manifest` and `export`, and its `export` takes a
  `CompiledOrchestrationSource`. `AdapterManifest` is an `attrs.frozen` record of name, type,
  export formats, capabilities and version.
- `compile_orchestration_source` and `compile_orchestration_plan` take `strict` with a default of
  `True` and `profile` with a default of `base`, and they validate the spec against
  `DEFAULT_METADATA_REGISTRY` before they build the plan.
- The four platform adapters exist in `platforms/airflow.py`, `platforms/dagster.py`,
  `platforms/prefect.py` and `platforms/dolphinscheduler.py`. In a probe each returned its
  manifest, raised `TypeError` for a raw spec, and returned a `dict` for the export format `dict`
  from a compiled source.
- Compilation left the spec equal and hash equal in the probe, and two compiles of equal specs
  gave equal plan payloads.
- `AdapterContext` is an `attrs.frozen` class with the five fields the record names. It lives in
  `di-effect-data`, not in this package. In the probe it refused an `attempt` of 0 with
  `ValueError` and stripped its strings. `_context_payload` maps the fields into the compiled
  context and adds `run_key`.
- Tests of the kind the first two acceptance conditions name exist and were not run for this
  review. [`test_airflow_adapter.py`](../../tests/unit/di_effect_orchestration/test_airflow_adapter.py)
  holds `test_airflow_adapter_export_parity` and `test_airflow_adapter_order_matches_io_execution`,
  the modules for the other three adapters hold an ordering test each, and
  [`test_adapter_contracts.py`](../../tests/unit/di_effect_orchestration/test_adapter_contracts.py)
  holds `test_assert_export_deterministic_requires_stable_payload`.

Not probed: no Airflow, Dagster, Prefect or DolphinScheduler SDK is installed in the probe
interpreter, so no provider-native export format was run. The rule that each adapter owns
provider-native projection only rests on reading.

Checked on the same day, the code differs from the decision in eight ways. None is repaired here.

- The governance profile demands nothing when the metadata is empty. In the probe a pipeline
  without metadata compiled under the profile `governance` with the default `strict`. With one
  unrelated key present, the same call raised `ValueError` and named `audit.sink` and
  `ownership.team`. `validate_metadata` in `di-effect-data` returns before the profile check when
  the mapping is empty. The fourth acceptance condition is not met for that case.
- The check behind the fifth acceptance condition is gone. The runbook registry listed SSOT-11 as
  a command of the repository tooling, whose implementation left with the tooling distribution on
  2026-11-14 (`85d392a43`). A search under `packages/` for the name of that check finds only
  `load_policy_registry` in `di-effect-data`. The kept tests that load the registry and reject
  invalid shapes and keys are in
  [`test_catalog.py`](../../tests/unit/di_effect_data/metadata/registry/test_catalog.py); they
  were not run for this review.
- The adapter-facing compile step refuses an unknown key by default. Because `strict` defaults to
  `True`, the probe's compile of a spec with an unregistered key raised `ValueError`. With `strict`
  set to `False` the plan carried one `warning` and kept the key. A caller who passes nothing
  therefore gets the strict behavior, not the warning the record describes for run time.
- The event run key is not always derived from `event.id`. `_event_run_key` falls back to the
  `run_id` of the context and then to the event name of the trigger. In the probe `event.id` with
  a partition gave both joined by a colon, a missing `event.id` with a context gave the `run_id`
  of the context, and a missing `event.id` without a context gave the event name, so every run of
  that trigger gets the same key. In each case `run_id` took the run key.
- No adapter emits a hook event. A search of the package sources for `emit_event` or
  `di_effect_core.hooks` prints no file; `runtime/compilation.py` imports `di_effect_core` twice.
- Two components of the table have no name in the code. A search of `packages` and `tests` for
  `ExportArtifact` or `ValidationProfile` prints no line, and the same search finds
  `CompiledOrchestrationSource` in 16 files. The profile is a `str` parameter, and `export` is
  annotated to return `object`.
- Audit and ownership metadata pass unchanged through the plan metadata only. The governance
  payload of the plan carries `ownership.team`, `ownership.contact` and `audit.sink` as stripped
  strings: the probe gave a team name with surrounding spaces and read it back without them.
- No durable execution shell exists. The record named Temporal as that shell. The Temporal worker
  modules of this package and the `temporalio` dependency of its manifest left on 2026-11-14
  (`6aeb5da45`), and the dependency left the root manifest the same day (`35adfbc18`). No manifest
  and no package module names `temporalio` today. The name `execution_ir` occurs nowhere under
  `packages/`. A package `di_effect_data/ir/execution/` exists, and `runtime/compilation.py`
  imports its emission module. Under the package sources Chronicle occurs in three core
  docstrings, each of which says that its module does no Chronicle persistence. The boundary of
  this record, that the adapter family stops before durable execution, did not change, so the
  change table gains no row.

The original Selection Guidance carried a decision tree, and the Architecture Boundary carried a
diagram; both moved to the [appendix](dr-0035-orchestration-adapter-contract/appendix.md) verbatim.
The original Appendix carried a minimal adapter protocol sketch, which was dropped. It copied
`OrchestrationAdapter` and `AdapterContext`, its `export` returned a mapping where the code returns
`object`, and its `PipelineSpec` held step names as strings, which the kept class does not. The
three policy precedence rules of the same Appendix are in the conflict rules above. For the
durable execution shell the guardrail cited a record on the repository kernel that is now
withdrawn; this record does not link it.

Related records: [DR-0002](dr-0002-effect-five-layer.md) for the effect architecture,
[DR-0008](dr-0008-backports-integration.md) for the retired backports,
[DR-0020](dr-0020-enterprise-architecture.md) for the ecosystem layout,
[DR-0021](dr-0021-config-dsl-syntax-sugar.md) for the config adapter,
[DR-0025](dr-0025-optional-dependencies.md) for optional dependencies,
[DR-0027](dr-0027-hook-contracts.md) for hook contracts,
[DR-0028](dr-0028-error-channel-policy.md) for the error channel,
[DR-0030](dr-0030-dependency-key-policy.md) for dependency keys,
[DR-0034](dr-0034-pipeline-dsl-specification.md) for the pipeline DSL and
[DR-0041](dr-0041-mece-package-ontology-and-extension-modes.md) for the package ontology.

Revisit if an orchestrator cannot preserve the shared plan, the deterministic order, the policy
precedence, the audit metadata and the adapter parity without mutating PipelineSpec.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P2. The record changed
as follows:

| Version | Date       | Class     | Change                                        |
| ------- | ---------- | --------- | --------------------------------------------- |
| 1.1     | 2026-04-19 | Clarified | Clarify adapter boundary vs durable execution |
| 1.0     | 2026-01-26 | Accepted  | Initial version                               |
