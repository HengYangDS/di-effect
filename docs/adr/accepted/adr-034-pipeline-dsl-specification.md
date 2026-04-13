# ADR-034: Pipeline DSL Extension Contract

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Last Updated**: 2026-03-01
- **Decision Date**: 2026-01-26
- **Updated**: 2026-02-11
- **Latest Version**: 1.2
- **Scope**: [di-effect-data](../../../packages/di-effect-data/README.md) / Module / pipeline DSL
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the extension-level PipelineSpec and StepSpec contract
> only; core runtime semantics are unchanged and no orchestration runtime is added to core.
>
> **Ops Note**: Pipeline edges are distinct from DI dependencies; compilation targets core
> [`Computation`](../../../packages/di-effect-core/src/di_effect_core/computation/core.py) and
> [`Injector`](../../../packages/di-effect-core/src/di_effect_core/injector/core.py).
>
> **Usage**: Treat the DSL as code-as-config; start from invariants, then constraints, then design.

______________________________________________________________________

## Table of Contents

- [Background](#background)
- [Problem Statement](#problem-statement)
- [Constraints](#constraints)
- [Decision](#decision)
- [Rationale](#rationale)
- [Impact Assessment](#impact-assessment)
- [Alternatives](#alternatives)

**Continued**:

- [References](#references)
- [Appendix](#appendix)
- [Version History](#version-history)

______________________________________________________________________

## Background

Enterprise data workflows require a minimal, deterministic pipeline DSL that can run locally and be
exported to multiple orchestrators without changing core semantics. A unified pipeline specification
reduces adapter drift and keeps application code small and testable.

The DSL must remain an extension: core runtime contracts (Result, Effect, Computation, Injector)
stay unchanged. The pipeline spec must compile to core constructs and preserve strict boundaries
around error handling and observability.

______________________________________________________________________

## Problem Statement

**Core Question**: What is the minimal, deterministic PipelineSpec contract that supports local
execution and orchestrator export without changing core runtime semantics?

### First-Principles Requirements - Invariants

- **Graph separation**: Pipeline edges are not DI dependencies; the two graphs remain distinct.
- **Determinism**: The same spec yields the same graph and export ordering.
- **Extension-only**: No changes to core runtime semantics or layers.

### Functional Requirements

- **Immutable spec**: PipelineSpec and StepSpec are immutable and hash-stable.
- **Metadata schema**: Metadata keys are dot-separated and lower-case; validation is based on the
  policy registry ([`di_effect_data/pkgdata/policy/registry.toml`](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml)) and is strict in CI; runtime
  warns and preserves unknown keys; [Policy DSL - Metadata
  Keys](../../guides/data-platform/appendix.md#policy-dsl---metadata-keys) mirrors the registry.
- **Validation profiles**: Validation applies a profile (base or governance) that defines required
  metadata keys.
- **Precedence**: Step metadata overrides pipeline metadata; adapter defaults only apply when
  metadata is missing.
- **Typed config boundary**: External config is typed and provided via
  [ADR-021](adr-021-config-dsl-syntax-sugar.md) adapters; no custom parser in core.
- **Compile target**: Compilation targets core
  [`Computation`](../../../packages/di-effect-core/src/di_effect_core/computation/core.py) and
  [`Injector`](../../../packages/di-effect-core/src/di_effect_core/injector/core.py) with explicit
  boundaries.

### Assumptions

- Steps are callables or
  [`Computation`](../../../packages/di-effect-core/src/di_effect_core/computation/core.py) /
  [`Effect`](../../../packages/di-effect-core/src/di_effect_core/runtime/effect.py) wrappers with
  DI dependencies declared via explicit markers in type annotations.
- Orchestrators map pipeline edges; DI resolution remains inside step execution.

### Non-Goals

- A proprietary DSL parser or config language in core.
- Orchestrator-specific runtime embedded in core.
- Implicit async or parallelism in the sync core path.

### Performance and Stability Targets

**Budget note**: Targets are centralized in [ADR Budget Targets](../../guides/perf/benchmarks.md).
This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in [`tox.ini`](../../../tox.ini) `envlist` (see
  [tox.ini](../../../tox.ini)).
- **Backports**: Allowed; typing-only backports use `typing_extensions`
  ([ADR-009](adr-009-type-variable-management.md)).
- **Project Standard**: Use
  [`di_effect_compat.attrs.frozen`](../../../packages/di-effect-compat/src/di_effect_compat/attrs.py)
  for value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)](../../../rules/guidelines/context_rationale.md#attrs-reduce-boilerplate)).
- **Dependency Versions**: Version ranges and markers are SSOT in
  [pyproject.toml](../../../pyproject.toml).
- **Core boundary**: Core semantics defined in [ADR-002](adr-002-effect-five-layer.md),
  [ADR-023](adr-023-result-type-definition.md), and
  [ADR-028](adr-028-error-channel-policy.md) remain unchanged.
- **Config boundary**: Config adapters are defined in
  [ADR-021](adr-021-config-dsl-syntax-sugar.md); no custom parser in core.
- **Dependency identity**: Named dependencies use NameKey and Path
  ([ADR-030](adr-030-dependency-key-policy.md)).

**Continued**:

- **Metadata SSOT**: The policy registry ([`di_effect_data/pkgdata/policy/registry.toml`](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml)) is the
  SSOT for approved metadata keys; [Policy DSL - Metadata
  Keys](../../guides/data-platform/appendix.md#policy-dsl---metadata-keys) is the documentation
  mirror; this ADR and [ADR-035](adr-035-orchestration-adapter-contract.md) define validation
  profiles and precedence.
- **Metadata exports**: Machine-readable JSON exports are optional, extension-owned, and derived
  from the policy registry.

______________________________________________________________________

## Decision

**Selected Approach**: Define an immutable PipelineSpec and StepSpec contract with explicit metadata
schema and graph separation, compiled to core
[`Computation`](../../../packages/di-effect-core/src/di_effect_core/computation/core.py) and
[`Injector`](../../../packages/di-effect-core/src/di_effect_core/injector/core.py).

### Key Properties Coverage

| Invariant        | How the design guarantees it                                  |
| ---------------- | ------------------------------------------------------------- |
| Graph separation | Pipeline edges are explicit and distinct from DI dependencies |
| Determinism      | Stable ordering and immutable spec objects                    |
| Extension-only   | No core runtime changes; compile to core                      |

### Key Object Mapping - SSOT

| Component    | Data Structure                                                                                      | Rationale                                |
| ------------ | --------------------------------------------------------------------------------------------------- | ---------------------------------------- |
| StepSpec     | [`di_effect_compat.attrs.frozen`](../../../packages/di-effect-compat/src/di_effect_compat/attrs.py) | Immutable step definition                |
| PipelineSpec | [`di_effect_compat.attrs.frozen`](../../../packages/di-effect-compat/src/di_effect_compat/attrs.py) | Immutable pipeline definition            |
| Metadata     | PMap[str, object]                                                                                   | Policy and integration hooks (immutable) |
| Edges        | Tuple\[Tuple[str, str], ...\]                                                                       | Pipeline graph, not DI graph             |

**Notes**:

- Metadata keys are dot-separated and lower-case.
- Unknown keys are preserved for forward compatibility.
- Spec builders normalize steps/edges into tuples and metadata into PMap for hash stability.
- PipelineSpec/builders infer edges from `inputs/outputs` and merge with explicit edges; if none are
  inferred or provided, builders fall back to linear chaining.
- Builder edge helpers accept step references (callables or StepSpec) and will register referenced
  steps to avoid duplication.
- StepSpec `fn` may be a callable,
  [`Computation`](../../../packages/di-effect-core/src/di_effect_core/computation/core.py), or
  [`Effect`](../../../packages/di-effect-core/src/di_effect_core/runtime/effect.py); builders
  normalize to
  [`Computation`](../../../packages/di-effect-core/src/di_effect_core/computation/core.py) for
  local execution.
- Metadata validation is strict in CI; runtime warns and preserves unknown keys.

### Contract Clarifications - PipelineSpec

- **Profile selection**: The validation profile is supplied by the caller (CI config or adapter).
  PipelineSpec does not infer governance vs base.
- **Strictness boundary**: CI runs strict validation; runtime warns and preserves unknown keys.
- **Metadata precedence**: Step metadata overrides pipeline metadata by key. Values are replaced (no
  deep-merge semantics).
- **Deterministic ordering**: Spec builders preserve tuple order; adapters/exporters must use
  deterministic ordering with stable tie-breakers (e.g., step name) when multiple valid orders
  exist.
- **Runtime semantics**: Steps execute through Injector/AsyncInjector; Result carries business
  failures, exceptions carry platform failures. Adapters must not reclassify Result vs exception
  boundaries.

### Policy Registry - SSOT

- Extension packages maintain approved metadata namespaces (for example `quality.*`, `lineage.*`,
  `governance.*`, `audit.*`, `ownership.*`, `partition.*`, `backfill.*`, `resource.*`, `sla.*`,
  `schema.*`, `catalog.*`, `obs.*`, `cache.*`, `trigger.*`, `source.*`, `sink.*`, `sql.*`,
  `ddb.*`, `lifecycle.*`, `release.*`).
- The policy registry ([`di_effect_data/pkgdata/policy/registry.toml`](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml)) is the SSOT for metadata
  keys; CI enforces policy registry lint (strict), runtime warns and preserves unknown keys.
- [Policy DSL - Metadata Keys](../../guides/data-platform/appendix.md#policy-dsl---metadata-keys)
  mirrors the policy registry, is generated, and must not be edited by hand.
- Policy registry updates are additive; breaking changes require a new major version of the
  extension.
- Extension packages may export machine-readable JSON snapshots for tooling; exports are derived
  from the policy registry and not edited by hand.

### Registry Format Rationale - TOML vs JSON/YAML

- **TOML (policy registry SSOT)**: Human-readable with comments; versioned as data and validated in
  CI.
- **Markdown (Policy DSL - Metadata Keys mirror)**: Documentation-friendly and reviewed alongside
  ADRs; generated from the policy registry.
- **JSON (optional export)**: Deterministic but unfriendly for human authoring (no comments,
  verbose); keep as derived export only.
- **YAML (config-only)**: YAML remains acceptable for environment overrides via
  [ADR-021](adr-021-config-dsl-syntax-sugar.md); it is not used for policy registry SSOT.

______________________________________________________________________

## Rationale

### Orchestrator-Specific DSLs

- **Strengths**: Quick to ship for a single orchestrator.
- **Constraints**: Fragmented policy handling and no parity guarantee.

### Standardized PipelineSpec - Selected

- **Strengths**: Spec determinism, portable tests, minimal application code.
- **Constraints**: Requires disciplined adapters and validation gates.

______________________________________________________________________

## Impact Assessment

### Advantages

- **Minimal app code**: Steps are simple functions with DI annotations.
- **Spec determinism**: Stable step/edge ordering enables reproducible orchestration.
- **Testable**: Local Injector run mirrors orchestrator execution.

### Risks and Mitigations

| Risk            | Impact                | Level  | Mitigation                             |
| --------------- | --------------------- | ------ | -------------------------------------- |
| Metadata sprawl | Inconsistent policies | Medium | Policy registry lint + key conventions |
| Adapter drift   | Export mismatch       | Medium | Parity tests and stable contract       |

### Performance Conclusion

No performance checks yet. Targets are defined in "Performance and Stability Targets" and enforced
at implementation stage.

**Acceptance**: Implementation stage only. See [Acceptance Gates - Executable
Checklist](../../guides/data-platform/adapters.md#acceptance-gates---executable-checklist) for the
canonical checklist.

1. Determinism tests (spec build/compile) pass and export ordering is stable.
1. Local Injector parity checks pass for representative pipelines (adapter parity gating is owned by
   [ADR-035](adr-035-orchestration-adapter-contract.md)).
1. Policy registry lint passes in CI (strict); runtime warns and preserves unknown keys.

______________________________________________________________________

## Alternatives

| Option                   | Assessment                  | Conclusion  |
| ------------------------ | --------------------------- | ----------- |
| Orchestrator-native DSLs | Fragmented and non-portable | Not adopted |
| Config-only pipelines    | Less type safety            | Not adopted |

______________________________________________________________________

## References

- [ADR-002](adr-002-effect-five-layer.md): Five-layer effect architecture
- [ADR-021](adr-021-config-dsl-syntax-sugar.md): Config adapter and syntax sugar
- [ADR-023](adr-023-result-type-definition.md): Result type definition
- [ADR-028](adr-028-error-channel-policy.md): Error channel policy
- [ADR-030](adr-030-dependency-key-policy.md): Dependency key policy
- [ADR-020](adr-020-enterprise-architecture.md): Enterprise architecture and ecosystem layout

______________________________________________________________________

## Appendix

### Spec Sketch - Illustrative Only

```python
from di_effect_compat.attrs import frozen, field
from typing import Callable, Tuple, Union
from pyrsistent import pmap
from pyrsistent.typing import PMap

from di_effect_core.computation.core import Computation
from di_effect_core.runtime.effect import Effect


@frozen
class StepSpec:
    name: str
    fn: Union[Callable[..., object], Computation, Effect]
    inputs: Tuple[str, ...] = ()
    outputs: Tuple[str, ...] = ()
    metadata: PMap[str, object] = field(factory=pmap, converter=pmap)


@frozen
class PipelineSpec:
    name: str
    steps: Tuple[StepSpec, ...]
    edges: Tuple[Tuple[str, str], ...]
    metadata: PMap[str, object] = field(factory=pmap, converter=pmap)
```

______________________________________________________________________

## Version History

| Version | Date       | Change                                                                        |
| ------- | ---------- | ----------------------------------------------------------------------------- |
| 1.2     | 2026-02-11 | Allow StepSpec fn to accept Computation/Effect wrappers                       |
| 1.1     | 2026-02-03 | Allow edge inference from inputs/outputs and step references in builder edges |
| 1.0     | 2026-01-26 | Initial version                                                               |
