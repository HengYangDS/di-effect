---
Status: stable
Date: 2026-05-14
---

# Architecture Layers

- **Last Updated**: 2026-05-14
- **Status**: Active
- **Reference map**: [Architecture](README.md)

These layers are a reading model over current authorities and source code. They are not a separate
module layout and do not override package ownership.

## Authority Trace

This layer model is derived from [`system/tao.md`](../../system/tao.md),
[ADR-002](../decisions/adr/accepted/adr-002-effect-five-layer.md), [ADR-040][adr-package-topology],
[ADR-041](../decisions/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md), core
package source, and package READMEs. Source code and accepted decisions remain authoritative.

## Layer Model

| Layer                         | Owns                                                                                                       | Current evidence                                                                                                                                                                                                                                                                                                                                                                  |
| ----------------------------- | ---------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Judgment and change authority | Tao, OpenSpec specs, ADRs, DECs, and active directives                                                     | [`system/tao.md`](../../system/tao.md), [`openspec/specs/README.md`](../../openspec/specs/README.md), [`docs/decisions/adr/adr-index.md`](../decisions/adr/adr-index.md), [`docs/decisions/dec/dec-index.md`](../decisions/dec/dec-index.md)                                                                                                                                      |
| Algebra and typing            | `Result`, `Effect`, `Computation`, dependency markers, and shared type variables                           | [`di_effect_core/result`](../../packages/di-effect-core/src/di_effect_core/result), [`runtime/effect.py`](../../packages/di-effect-core/src/di_effect_core/runtime/effect.py), [`computation/core.py`](../../packages/di-effect-core/src/di_effect_core/computation/core.py), [`types.py`](../../packages/di-effect-core/src/di_effect_core/types.py)                             |
| Registry and graph            | Dependency keys, registration, aliases, versioning, dependency graph, cycles, and graph export             | [`keys/core.py`](../../packages/di-effect-core/src/di_effect_core/keys/core.py), [`registry/core.py`](../../packages/di-effect-core/src/di_effect_core/registry/core.py), [`graph/core.py`](../../packages/di-effect-core/src/di_effect_core/graph/core.py)                                                                                                                       |
| Execution                     | Injector variants, plan compilation, plan cache, scopes, and resource limits                               | [`injector/variants`](../../packages/di-effect-core/src/di_effect_core/injector/variants), [`compiler/core.py`](../../packages/di-effect-core/src/di_effect_core/compiler/core.py), [`injector/plan_cache`](../../packages/di-effect-core/src/di_effect_core/injector/plan_cache), [`scope`](../../packages/di-effect-core/src/di_effect_core/scope)                              |
| Extension and projection      | Hooks, observability plugins, data/orchestration projections, adapters, governance, and surface transports | [`hooks/core.py`](../../packages/di-effect-core/src/di_effect_core/hooks/core.py), [`di-effect-observability`](../../packages/di-effect-observability/README.md), [`di-effect-data`](../../packages/di-effect-data/README.md), [`di-effect-orchestration`](../../packages/di-effect-orchestration/README.md), [`di-effect-adapters`](../../packages/di-effect-adapters/README.md) |

## Data Flow

| Step                 | Input                                          | Owner                                               | Output                                                                                       |
| -------------------- | ---------------------------------------------- | --------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| Declare dependencies | Types, names, markers, and callable signatures | `keys`, `markers`, `computation`                    | Normalized dependency metadata                                                               |
| Register factories   | `DepKey`, factory, scope, aliases              | `registry`, `injector/services/*/registration.py`   | Versioned registry entries, registration metadata, and inferred or explicit dependency edges |
| Build execution plan | `Computation`, registry version, graph version | `compiler/core.py`, `injector/plan_ops/compile.py`  | `ExecutionPlan` with snapshots and compatibility data                                        |
| Resolve dependencies | Plan dependencies and overrides                | `injector/resolve_ops`, `scope`, `runtime/lazy.py`  | Runtime context for the computation                                                          |
| Execute computation  | Context and `Effect`                           | `injector/plan_ops/execute.py`, `runtime/effect.py` | `Result[E, T]`                                                                               |
| Emit diagnostics     | Events, errors, metrics, plan-cache state      | `hooks`, `events`, `diagnostics`, `observability`   | Structured events, diagnostics snapshots, and plugin output                                  |

## Dependency Direction

- Core algebra does not depend on adapters, data, orchestration, governance, observability, surface,
  AI, CLI, or tooling packages.
- Extension packages depend on core contracts and hook surfaces; they do not become alternate core
  runtimes.
- Provider-specific dependencies stay optional and package-local. The package README and
  `pyproject.toml` own exact extras.
- Package roots remain declaration-only. Architecture examples must import explicit submodules.

## Concurrency Posture

| Runtime surface                                                                                         | Use when                                                 | Boundary                                           |
| ------------------------------------------------------------------------------------------------------- | -------------------------------------------------------- | -------------------------------------------------- |
| [`Injector`](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py)                | Single-threaded synchronous resolution and execution     | Not thread-safe and not async                      |
| [`ThreadSafeInjector`](../../packages/di-effect-core/src/di_effect_core/injector/variants/threading.py) | Multi-threaded sync resolution with guarded scope writes | Not for async-only workflows                       |
| [`AsyncInjector`](../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py)        | Asyncio resolution, execution, and scopes                | Sync resolution APIs are intentionally unavailable |

Concurrency behavior is owned by the injector variant source, not by architecture prose. Update this
document only after the source and relevant ADR or OpenSpec authority have changed.

[adr-package-topology]: ../decisions/adr/accepted/adr-040-package-topology-and-canonical-host-convergence.md
