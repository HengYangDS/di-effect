# di-effect-orchestration

Canonical orchestration, messaging, reactive, and saga surface for di-effect.

---

## Scope

- `di_effect_orchestration.contracts`: adapter interfaces and assertion helpers.
- `di_effect_orchestration.platforms`: external platform adapters and provider-specific projection
  helpers such as Airflow XCom.
- `di_effect_orchestration.workers`: durable execution and worker-fabric helpers such as Temporal
  worker-domain contracts.
- `di_effect_orchestration.runtime`: shared compilation, export, and in-memory runtime helpers.
- `di_effect_orchestration.patterns`: reusable coordination patterns such as reactive flows and
  sagas.
- `di_effect_orchestration.stream`: broker-facing stream transports and scope helpers.

External orchestrator adapters do not recompute DAG semantics locally.
`di_effect_orchestration.runtime.compilation.compile_orchestration_plan()` resolves deterministic
order, edges, roots, trigger semantics, governance, lineage or asset bindings, normalized runtime
context, and IR artifacts once. For a reusable adapter input, call
`di_effect_orchestration.runtime.compilation.compile_orchestration_source()` and pass the result to
one provider adapter; platform `export()` is a projection-only surface over that compiled source.
The public compiled model surface is split by concern:
`di_effect_orchestration.runtime.compiled.artifacts` (`CompiledAssetBinding`,
`CompiledOrchestrationTrigger`), `di_effect_orchestration.runtime.compiled.plan`
(`CompiledOrchestrationTask`, `CompiledOrchestrationPlan`), and
`di_effect_orchestration.runtime.compiled.source` (`CompiledOrchestrationSource`). When one business
pipeline must project into multiple external control planes, compile explicitly once and pass that
compiled source to `di_effect_orchestration.runtime.projection_bundle.build_projection_bundle()` to
project many. `CompiledOrchestrationSource` bundles the compiled plan with validated executable task
bindings only; it does not retain `PipelineSpec` as an adapter-facing escape hatch. Tracked tool
entrypoints should precompile explicitly before calling provider adapters or projection bundles so
the orchestration runtime remains the only compile boundary.

Provider facts are also single-sourced. `di_effect_orchestration.runtime.providers.registry` owns
provider ids, package requirements, supported versions, local-stack images, export formats,
capabilities, and policy bindings. The adjacent provider modules are derived seams:
`runtime.providers.model` holds immutable value models, `runtime.providers.projection` derives
adapter manifests and export-format resolution, and `runtime.providers.dependencies` derives lazy
optional dependency probes. Platform adapters should import those seams rather than redeclaring
manifest facts, optional dependency handles, or format validation.

---

## Positioning

- `workers` owns repo-system durable execution shells. Temporal is the current canonical worker
  fabric for unattended repository runtime.
- `platforms` owns external orchestrator adapters. Airflow, Dagster, Prefect, and DolphinScheduler
  compile capability workflows from pipeline projections and remain optional from the perspective of
  repo-kernel runtime readiness.
- A future Argo Workflows adoption would be judged as a worker or execution-shell decision over the
  same execution boundary, not as another external DAG adapter.

---

## External Orchestrators

- Airflow, Dagster, Prefect, and DolphinScheduler are optional control-plane projections over
  `CompiledOrchestrationSource` values derived from `PipelineSpec`, not alternate kernel runtimes.
- Tool surfaces under `tools/airflow`, `tools/dagster`, `tools/prefect`, and
  `tools/dolphinscheduler` are expected to build through the canonical adapters rather than
  hand-roll provider-native graphs.
- Native provider artifacts remain valuable, but only after the shared adapter-facing compilation
  plan has fixed semantics once for every provider.

---

## Usage

```python
import di_effect_orchestration.stream.kafka
```

Import explicit submodules; the package root exports no public API.

---

## Optional extras

- `airflow`
- `dagster`
- `dolphinscheduler`
- `kafka`
- `prefect`
- `rabbitmq`
- `rx`
- `all` (union of extras)

See [`pyproject.toml`](pyproject.toml) for exact requirements.

---

## Release history

- [docs/operations/release/CHANGELOG.md](../../docs/operations/release/CHANGELOG.md)
- [docs/operations/release/README.md](../../docs/operations/release/README.md)

---

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md][ref-1]

[ref-1]: ../../docs/guides/reference/quick-reference.md
