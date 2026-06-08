---
id: ADR-027-hook-contracts
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-26
decision_version: 1.4
decision_changed: 2026-02-18
record_reviewed: 2026-05-13
summary: Hook Contracts and Event Taxonomy
supersedes:
superseded_by:
links:
---

# ADR-027: Hook Contracts and Event Taxonomy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Decision Version**: 1.4
- **Decision Change Date**: 2026-02-18
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core / hooks
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines hook interfaces, event names, envelope schema, and
> error-handling rules for core events; it does not define sink implementations or plugin
> configuration.
>
> **Ops Note**: Hook contracts and event taxonomy are SSOT here; implementations live in
> [`di_effect_core.hooks.core`][implementation-core-implementation].
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Use this ADR as the single authority for hook interfaces, event names, and payload
> fields; plugins and docs must not redefine payload schemas.

---

## Table of Contents

- [Background](#background)
- [Problem Statement](#problem-statement)
- [Constraints](#constraints)
- [Decision](#decision)
- [Rationale](#rationale)
- [Selection Guidance](#selection-guidance)
- [Architecture Boundary](#architecture-boundary)

**Continued**:

- [Impact Assessment](#impact-assessment)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

Hooks are the primary extensibility mechanism for observability, optional dependency telemetry, and
future enterprise integrations. Without a formal contract, hook names and payload fields drift
across modules, making plugins fragile and hard to evolve.

Enterprise deployments require stable, versioned hook interfaces with strict safety guarantees. A
single event taxonomy reduces ambiguity and creates a predictable integration surface.

---

## Problem Statement

**Core Question**: How do we define a stable hook taxonomy and payload schema that preserves safety,
minimizes overhead, and supports long-term extensibility?

### First-Principles Requirements - Invariants

- **Semantic invariant**: Hook names and payload schemas are stable and versioned.
- **Behavioral invariant**: Hook emission must never raise; plugin failures cannot affect core
  execution.

### Functional Requirements

- Define canonical event names for DI resolution, computation execution, scope lifecycle, and
  optional dependencies.
- Define hook interfaces (`on_event`, `encode`) and the envelope schema used by core.
- Define required payload fields and permitted optional fields for each event.
- Keep payloads small, JSON-safe, and deterministic.
- Allow safe extension via optional fields without breaking existing plugins.
- Keep core hooks data-only; any sinks, exporters, or retries remain extension-only.

### Assumptions

- **Pluggy**: Hooks are implemented via pluggy in
  [`di_effect_core.hooks.core`][implementation-core-implementation].
- **Optionality**: Hooks are no-op when no plugins are registered.

### Non-Goals

- Plugin discovery or configuration policy.
- Sink-specific formatting or output routing.
- Cross-process event aggregation.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).
- **Dependency reuse**: Use pluggy (core dependency) for hook contracts.
- **Dependency policy**: Curated dependencies are allowed; zero-dependency is not a goal.
- **Safe encoding**: Payloads must be safe-encodable ([ADR-026](adr-026-serialization-strategy.md)).
- **Error policy**: Hook errors are swallowed ([ADR-028](adr-028-error-channel-policy.md)).
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../../pyproject.toml).

**Continued**:

- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Define a small hook interface (`on_event`, `encode`), emit standardized
`EventEnvelope` objects with a canonical event taxonomy, and enforce a no-raise policy for all hook
emissions.

### Key Properties Coverage

| Invariant            | How the design guarantees it                                                                                                        |
| -------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| Stable taxonomy      | Single hook list in this ADR and [`di_effect_core.hooks`](../../../../packages/di-effect-core/src/di_effect_core/hooks/__init__.py) |
| No-raise hook safety | Emission wrapper suppresses plugin exceptions                                                                                       |

### Hook Interface - SSOT

| Hook name  | Required args          | Purpose                                                     |
| ---------- | ---------------------- | ----------------------------------------------------------- |
| `on_event` | `event: EventEnvelope` | Handle core event envelope                                  |
| `encode`   | `obj`, `obj_type`      | Custom encoder used by `serde.hooks.safe_encode_with_hooks` |

### Event Taxonomy - SSOT

| Event name             | Required payload fields                                         | Optional payload fields             | Purpose                        |
| ---------------------- | --------------------------------------------------------------- | ----------------------------------- | ------------------------------ |
| `di.resolve.start`     | `dependency`, `scope`, `path`, `backend`                        | -                                   | Start DI resolution            |
| `di.resolve.end`       | `dependency`, `scope`, `path`, `backend`, `duration_ms`         | -                                   | End DI resolution              |
| `di.resolve.error`     | `dependency`, `scope`, `path`, `backend`, `error`, `error_type` | `error_code`                        | DI resolution failure          |
| `di.computation.start` | `computation`                                                   | -                                   | Start Computation execution    |
| `di.computation.end`   | `computation`, `duration_ms`                                    | -                                   | End Computation execution      |
| `di.scope.enter`       | `scope`, `bindings`                                             | -                                   | Scope enter event              |
| `di.scope.exit`        | `scope`, `stats`                                                | -                                   | Scope exit event               |
| `di.optional.resolve`  | `package`, `spec`, `status`, `version`                          | `error`, `error_type`, `error_code` | Optional dependency resolution |

### EventEnvelope Schema - SSOT

All hook emissions use a standardized envelope with these required fields:

- `name`: str (event name)
- `timestamp`: float (epoch seconds)
- `schema_version`: int (envelope schema version)
- `severity`: str (`info`, `warning`, `error`)
- `payload`: mapping (event-specific data, JSON-safe)
- `context`: mapping (execution context)
- `tags`: list/tuple of strings

Context mapping required keys when applicable:

- `registry_version`: int
- `graph_version`: int
- `path`: list of dependency identifiers (resolution events)
- `scope_name`: str
- `backend.map`: dict (map backend selection info)

Optional context keys include `correlation_id`, `run_id`, `scope_id`, `trace_id`, and `span_id`.
Additional optional keys must be namespaced (example: `otel.span_id`).

**Notes**:

- Payloads must be JSON-safe or safe-encodable ([ADR-026](adr-026-serialization-strategy.md)).
- Event payload fields and envelope schema are additive-only; removing fields is a breaking change.
- `context` is a mapping to keep emission overhead minimal; do not allocate large objects in hot
  paths.

---

## Rationale

### Free-form Event Dictionaries

- **Strengths**: Flexible and straightforward to extend.
- **Constraints**: No stability guarantees; high drift risk.

### Canonical Taxonomy + Schema - Selected

- **Strengths**: Stable, reviewable contracts; safe plugin interoperability.
- **Constraints**: Requires discipline to keep hook additions additive-only.

---

## Selection Guidance

- Use hooks for observability and optional dependency telemetry only.
- Keep payloads small and deterministic; avoid high-cardinality values.
- Use `context` for optional fields instead of widening core signatures.
- Keep app-layer minimization patterns intact; hooks must not add implicit runtime wiring.
- Use [`di_effect_core.optional.hooks.optional_with_hooks`][implementation-hooks-implementation]
  when optional resolution events are required.

### Decision Tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Need extension?]) --> Q1{Core event?}
 Q1 -->|Yes| A1[Use hook taxonomy]
 Q1 -->|No| A2[Keep local cb]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class A1,A2 step
 class Q1 decision
 class Start terminal
```

### Derivation Steps - From Invariants to Design

1. Stable contracts -> single hook list + schema in this ADR.
1. Safety invariant -> emission wrapper suppresses exceptions.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 56.0, "padding": 12.0, "rankSpacing": 68.0}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["di-effect-core"]
 direction TB
 Hooks["Hook events"]:::core
 Specs["Hook taxonomy"]:::core
 Hooks --> Specs
 end
 subgraph Plugins["Plugins"]
 direction TB
 Obs["Observability"]:::boundary
 Optional["Optional deps"]:::boundary
 end
 Hooks --> Obs
 Hooks --> Optional
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
```

**Isolation Mechanism**: Core emits structured events only; plugins handle sinks and side effects.

---

## Impact Assessment

### Advantages

- **Stability**: Single, versioned hook contract.
- **Safety**: Plugin failures do not affect runtime.
- **Extensibility**: New hooks can be added without breaking existing plugins.

### Risks and Mitigations

| Risk                                                                | Impact                  | Level  | Mitigation                       |
| ------------------------------------------------------------------- | ----------------------- | ------ | -------------------------------- |
| Overloaded payloads                                                 | Performance regressions | Medium | Keep payloads small; use context |
| Drift across docs and code ([ADR_CODE_LINKS](../adr-code-links.md)) | Plugin breakage         | Medium | ADR is SSOT; enforce in reviews  |

**Acceptance**: Implementation stage only.

1. Hook specs in [`di_effect_core.hooks.core`][implementation-core-implementation] expose `on_event`
   and `encode`, and event taxonomy matches this ADR.
1. Hook emission is wrapped and never raises.
1. Payload schemas are covered by unit tests.

---

## Alternatives

| Option                       | Assessment                          | Conclusion  |
| ---------------------------- | ----------------------------------- | ----------- |
| Hard-coded logging in core   | Violates neutrality and testability | Not adopted |
| Ad-hoc hook names per module | High drift risk                     | Not adopted |

---

## References

- **[ADR-011](adr-011-observability-strategy.md)**: Observability strategy
- **[ADR-015](adr-015-opentelemetry.md)**: OpenTelemetry integration
- **[ADR-025](adr-025-optional-dependencies.md)**: Optional dependencies
- **[ADR-028](adr-028-error-channel-policy.md)**: Error channel policy
- pluggy: <https://pypi.org/project/pluggy/>

---

## Appendix

### Design Prototypes - Representative Examples

#### Hook specs - illustrative

```python
from pluggy import HookspecMarker
from di_effect_core.events.envelope import EventEnvelope

hookspec = HookspecMarker("di_effect_core")


class HookSpecs:
    @hookspec
    def on_event(self, event: EventEnvelope) -> None:
        pass

    @hookspec
    def encode(self, obj, obj_type) -> object:
        pass
```

#### Safe hook emission wrapper

```python
def emit_event(pm, event) -> None:
    hook = getattr(pm.hook, "on_event", None)
    if not hook:
        return
    try:
        hook(event=event)
    except Exception:
        return
```

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                                         | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | ----------------------------------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 1.4     | 2026-02-18 | Clarified    | Align hook module paths to `hooks.core` and optional hooks adapter      | Narrows interpretation without expanding decision authority.       | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.3     | 2026-02-10 | Amended      | Add schema_version + context identifiers + error_code in event payloads | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 1.2     | 2026-01-31 | Amended      | Switch to event envelope (`on_event`) and encoder hook (`encode`)       | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 1.1     | 2026-01-29 | Amended      | Reinforce data-only hooks and dependency policy                         | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 1.0     | 2026-01-26 | Accepted     | Initial version                                                         | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[implementation-core-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/hooks/core.py
[implementation-hooks-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/optional/hooks.py
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
