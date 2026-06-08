---
id: ADR-026-serialization-strategy
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-24
decision_version: 1.5
decision_changed: 2026-02-19
record_reviewed: 2026-05-13
summary: Serde Serialization Strategy
supersedes:
superseded_by:
links:
---

# ADR-026: Serde Serialization Strategy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P2
- **Status**: Accepted
- **Decision Date**: 2026-01-24
- **Decision Version**: 1.5
- **Decision Change Date**: 2026-02-19
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Module / serde
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the serialization strategy for the serde module,
> including evaluation of third-party serializers; it does not define API schema validation or
> network payload contracts.
>
> **Ops Note**: Dependency ranges and extras are SSOT in
> [`pyproject.toml`](../../../../pyproject.toml); optional integration uses
> [`di_effect_core.optional.core`][implementation-core-implementation].
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Prefer safe, deterministic encoding for logs and diagnostics; schema validation remains
> outside core.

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
- [Compatibility Strategy](#compatibility-strategy)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

The current serde module provides a safe encoder and JSON integration for logging, diagnostics, and
best-effort API responses. It handles core Python types, collections with cycle detection,
structured exceptions, and optional scientific types, and it supports hook-based encoders via an
opt-in wrapper without changing core logic.

Requests to adopt marshmallow or similar libraries require a clear boundary: schema-driven
serialization and validation are valuable for API contracts, but they introduce dependencies,
require explicit schemas, and shift the module away from its "safe, dependency-robust,
exception-free" contract.

di-effect-core favors dependency-robust choices; serde still keeps a safe stdlib-first default and
uses optional adapters for schema or performance-oriented libraries.

This ADR evaluates marshmallow and other serialization options and sets the strategy for core and
optional integrations.

---

## Problem Statement

**Core Question**: What serialization strategy should serde adopt, and how should third-party
serializers (marshmallow, pydantic, cattrs, msgspec, orjson, ujson/rapidjson, jsonpickle) be
integrated without violating core guarantees?

### First-Principles Requirements - Invariants

- **Safe encoding**: Encoding must not raise in logging or diagnostics paths.
- **Deterministic output**: Equivalent inputs produce stable outputs, with explicit truncation
  rules.
- **Dependency-robust core**: Core serde must remain safe and deterministic without requiring schema
  or C-extension dependencies; adapters may use them.

### Functional Requirements

- JSON-safe output for primitives, collections, temporal types, enums, UUIDs, decimals, and
  exceptions.
- Cycle detection for collections and exception chains.
- Extensibility via opt-in hook-based encoders or registries.
- Optional integration with external libraries via lazy, explicit opt-in.
- Thread-safe registry and cache behavior.

### Assumptions

- The primary use case is logging, diagnostics, and telemetry, not schema-bound API contracts.
- Downstream services can adopt schema validation frameworks independently.

### Non-Goals

- Full schema validation or round-trip serialization for arbitrary objects.
- Binary formats or cross-language schema interoperability.
- Automatic dependency installation or network-based resolution.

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
- **Dependency Policy**: Core remains stdlib-first; optional adapters are explicit and lazy.
- **Dependency reuse**: Prefer mature packages in [`pyproject.toml`](../../../../pyproject.toml);
  avoid bespoke frameworks.
- **Dependency Versions**: Version ranges and extras are SSOT in
  [pyproject.toml](../../../../pyproject.toml).
- **Safe encoder contract**: Exception-free, deterministic, dependency-robust behavior (SSOT in this
  ADR).

**Continued**:

- **Optional dependency handling**: Lazy and explicit via
  [`di_effect_core.optional.core`][implementation-core-implementation] (see
  [ADR-025](adr-025-optional-dependencies.md)).
- **Hook safety**: Hook failures must not raise (see [ADR-011](adr-011-observability-strategy.md)).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Keep the internal safe encoder and JSON integration as the core serialization
path, and allow optional adapters for third-party serializers via an opt-in hook wrapper
([`serde.hooks.safe_encode_with_hooks`][implementation-hooks-implementation]) and lazy optional
dependencies. Marshmallow and similar schema frameworks are not core dependencies.

### Key Properties Coverage

| Invariant              | How the design guarantees it                  |
| ---------------------- | --------------------------------------------- |
| Safe encoding          | Hook-free core with fallback encoding paths   |
| Deterministic output   | Stable encoding rules and explicit truncation |
| Dependency-robust core | Base path requires no optional serializers    |

### Key Object Mapping - SSOT

| Component                                                                                                     | Data Structure | Rationale                                    |
| ------------------------------------------------------------------------------------------------------------- | -------------- | -------------------------------------------- |
| [`serde.safe_encode`](../../../../packages/di-effect-core/src/di_effect_core/serde/core.py)                   | Function       | Safe best-effort encoder for logs            |
| [`serde.SafeJSONEncoder`](../../../../packages/di-effect-core/src/di_effect_core/serde/core.py)               | Class          | JSON integration via stdlib                  |
| [`serde.hooks.safe_encode_with_hooks`](../../../../packages/di-effect-core/src/di_effect_core/serde/hooks.py) | Function       | Hook-aware encoder wrapper                   |
| `plugins.hook.encode`                                                                                         | Hook           | Extension point for custom encoders (opt-in) |
| [`optional`](../../../../packages/di-effect-core/src/di_effect_core/optional/core.py)                         | Proxy          | Optional adapters with lazy import           |

**Notes**:

- Schema frameworks are evaluated as optional adapters, not core.
- Performance-oriented JSON backends may be used only as optional fast paths.

---

## Rationale

### Internal safe encoder + opt-in hooks - Selected

- **Strengths**: Safe for logging, deterministic, dependency-robust, extensible, compatible with
  optional adapters.
- **Constraints**: Not a full schema validation system; best-effort output.

### Marshmallow as core

- **Strengths**: Explicit schema validation and serialization contracts.
- **Constraints**: Requires schema definitions, adds dependency surface, not suitable for arbitrary
  objects or log-safe encoding.

### Pydantic as core

- **Strengths**: Strong typed models and validation.
- **Constraints**: Model-centric and heavy; introduces version compatibility and API coupling.

### cattrs / dataclasses-focused tooling as core

- **Strengths**: Good fit for attrs-based mapping (dataclasses not used in core).
- **Constraints**: Requires structured models; limited utility for ad-hoc objects and exceptions.

### msgspec / orjson / ujson / rapidjson as core

- **Strengths**: High performance JSON encoding.
- **Constraints**: Still requires default encoders for custom types; C-extension wheel availability;
  not cycle-safe by default.

### jsonpickle as core

- **Strengths**: Serializes arbitrary object graphs with minimal configuration.
- **Constraints**: Includes type metadata, security concerns, and non-deterministic output;
  unsuitable for logs and telemetry.

---

## Selection Guidance

- Use `serde.safe_encode` for logging, diagnostics, and exception serialization.
- Use marshmallow or pydantic in application code when strict API schemas are required.
- Use cattrs for attrs-based structured internal payloads (no dataclasses).
- Use optional performance backends (orjson for JSON, msgpack for binary) only when performance
  checks prove value.

### Decision Tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Need serialize]) --> Q1{Need schema?}
 Q1 -->|Yes| A1[Use marsh/pyd]
 Q1 -->|No| Q2{Need fast JSON?}
 Q2 -->|Yes| A2[orjson + safe]
 Q2 -->|No| A3[safe_encode+json]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class A1,A2,A3 step
 class Q1,Q2 decision
 class Start terminal
```

### Derivation Steps - From Invariants to Design

1. Safe encoding invariant -> `serde.safe_encode` never raises; failures return safe strings.
1. Deterministic output -> cycle detection, truncation rules, and stable ordering in core encoders.
1. Dependency-robust core -> stdlib `json` by default; schema libs remain optional adapters.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 U["User code"] --> S["serde.safe_encode"]
 U["User code"] --> SH["safe_encode_hooks"]
 SH --> S
 S --> J["SafeJSONEncoder"]
 SH --> H["pluggy encode hook"]
 H --> A["Optional adapters"]
 A --> O["optional.py"]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class A,H,J,O,S,SH,U step
 class adapters,py,SafeJSONEncoder terminal
```

---

## Impact Assessment

### Advantages

- Stable, dependency-robust core that is safe for logs and diagnostics.
- Clear separation between best-effort encoding and schema validation.
- Optional adapters provide flexibility without core bloat.

### Risks and Mitigations

| Risk                           | Impact                      | Level  | Mitigation                                 |
| ------------------------------ | --------------------------- | ------ | ------------------------------------------ |
| Users expect schema validation | Misuse of safe_encode       | Medium | Documentation and selection guidance       |
| Optional adapters drift        | Inconsistent behavior       | Low    | Keep adapters thin; test hooks             |
| Performance gaps vs C libs     | Slower dumps for large data | Low    | Optional fast path with performance checks |

---

## Compatibility Strategy

- **Fallback path**: stdlib `json` + `serde.safe_encode` (default).
- **Fast path**: optional `orjson` adapter if installed in the Python 3.12+ runtime; msgspec is
  evaluation-only unless supplied by users.
- **Binary path**: optional `msgpack` adapter may be provided via the performance extra; not used
  for log-safe JSON.
- **Selection rule**: explicit opt-in in application code or plugin registration.
- **Adapter rules**: adapters must be lazy via `optional()` and must return `None` to defer when
  unsupported.
- **Version gating**: adapters must honor the project Python support policy; no core hard-dep on
  libs that drop 3.6.

---

## Alternatives

| Option                                 | Assessment                                              | Conclusion  |
| -------------------------------------- | ------------------------------------------------------- | ----------- |
| Safe encoder + opt-in hooks            | Fits safe encoder contract and dependency policy        | Selected    |
| Marshmallow as core                    | Schema-first; heavy and not for ad-hoc log encoding     | Not adopted |
| Pydantic as core                       | Model-centric and heavy; coupling risk                  | Not adopted |
| cattrs as core                         | Structured types only; insufficient for general objects | Not adopted |
| msgspec/orjson/ujson/rapidjson as core | Performance only; still need encoders and wheels        | Not adopted |
| jsonpickle as core                     | Non-deterministic and security-sensitive                | Not adopted |

---

## References

- **[ADR-011](adr-011-observability-strategy.md)**: Observability Strategy
- **[ADR-023](adr-023-result-type-definition.md)**: Result Type Definition (uses safe encoder
  contract)
- **[ADR-025](adr-025-optional-dependencies.md)**: Optional Dependencies
- **[ADR-027](adr-027-hook-contracts.md)**: Hook contracts and event taxonomy
- [`pyproject.toml`](../../../../pyproject.toml)
- [`tox.ini`](../../../../tox.ini)
- `SECURITY.md`

---

## Appendix

### Design Prototypes - Representative Examples

#### Safe Encode Usage - Illustrative Only

```python
import json
from di_effect_core.serde.core import safe_encode

obj = {"error": "Missing dependency", "path": ["UserService", "Database"]}
payload = safe_encode(obj)
data = json.dumps(payload, sort_keys=True)
```

Notes:

- `safe_encode` never raises; it produces JSON-safe primitives and collections.
- Deterministic output is enforced by sorted keys at the JSON boundary.

#### Optional Adapter Sketch - Illustrative

```python
from typing import Any
from di_effect_core.hooks.core import hookimpl
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available


@hookimpl
def encode(obj: Any, obj_type: Any) -> Any:
    orjson = optional("orjson")
    if not optional_available(orjson):
        return None
    try:
        return orjson.dumps(obj).decode("utf-8")
    except Exception:
        return None
```

Notes:

- `orjson` is an optional Python 3.12+ performance dependency.
- Adapters must return `None` to defer when unsupported.
- Use `serde.hooks.safe_encode_with_hooks` to invoke hook-based encoders.

### Candidate Library Notes - High Level

- **marshmallow**: Schema-driven validation and serialization; best for explicit API contracts.
- **pydantic**: Model validation and serialization; strong typing with higher dependency weight.
- **cattrs**: Great for attrs conversion; still requires structured models.
- **msgspec**: High-performance typed serialization; best as optional fast path.
- **orjson**: Fast JSON dumps; still needs custom defaults for complex objects.
- **ujson/rapidjson**: Fast JSON encoders; behavior and compatibility vary by version.
- **jsonpickle**: Arbitrary object graphs; includes type metadata and is not log-safe.

### Evaluation Matrix - Qualitative

Notes:

- Ratings are relative and intentionally coarse; verify version support against CI before adopting.
- "Best-effort safety" means avoiding exceptions in log/telemetry paths.

| Library         | Schema | Best-effort safety | Determinism | Fit          |
| --------------- | ------ | ------------------ | ----------- | ------------ |
| safe_encode     | None   | High               | High        | Core         |
| marshmallow     | High   | Low                | High        | App          |
| pydantic        | High   | Low                | High        | App          |
| cattrs          | Med    | Med                | Med         | Opt/App      |
| msgspec         | High   | Low                | High        | Opt          |
| orjson          | None   | Low                | Med         | Opt          |
| ujson/rapidjson | None   | Low                | Med         | Opt          |
| jsonpickle      | None   | Med                | Low         | Not for core |

| Library         | Perf | Dependency weight | Cycle safety | Fit          |
| --------------- | ---- | ----------------- | ------------ | ------------ |
| safe_encode     | Med  | Low               | High         | Core         |
| marshmallow     | Med  | Med               | Low          | App          |
| pydantic        | Med  | High              | Low          | App          |
| cattrs          | Med  | Low               | Low/Varies   | Opt/App      |
| msgspec         | High | Med               | Low/Varies   | Opt          |
| orjson          | High | Med               | Low          | Opt          |
| ujson/rapidjson | High | Med               | Low          | Opt          |
| jsonpickle      | Low  | Med               | Med/Varies   | Not for core |

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                                | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | -------------------------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 1.5     | 2026-02-19 | Amended      | Shorten Mermaid labels to meet SSOT lint limits                | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 1.4     | 2026-02-18 | Clarified    | Align hook and optional import paths with core layout          | Narrows interpretation without expanding decision authority.       | [References](#references) + [Decision](#decision)                       |
| 1.3     | 2026-01-29 | Clarified    | Align optional availability checks with `optional_available()` | Narrows interpretation without expanding decision authority.       | [Decision](#decision) + [Rationale](#rationale)                         |
| 1.2     | 2026-01-26 | Amended      | Centralize ADR budget targets in BENCHMARK_SPEC                | Changes active ruling while preserving the decision identity.      | [Performance and Stability Targets](#performance-and-stability-targets) |
| 1.0     | 2026-01-24 | Accepted     | Initial draft and library evaluation                           | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[implementation-core-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/optional/core.py
[implementation-hooks-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/serde/hooks.py
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
