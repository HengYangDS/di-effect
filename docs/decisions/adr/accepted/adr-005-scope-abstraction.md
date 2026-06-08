---
id: ADR-005-scope-abstraction
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-21
decision_version: 2.3
decision_changed: 2026-02-19
record_reviewed: 2026-05-13
summary: Scope Lifecycle Abstraction
supersedes:
superseded_by:
links:
---

# ADR-005: Scope Lifecycle Abstraction

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Decision Version**: 2.3
- **Decision Change Date**: 2026-02-19
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the core Scope lifecycle abstraction; user-defined
> lifecycles are out of scope; it applies to
> [di-effect-core](../../../../packages/di-effect-core/README.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Scope governs object lifetime and isolation without constraining user data structures.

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

Different dependencies require different lifetimes: singletons for shared services, transients for
stateless components, and request-level isolation for per-request context.

A unified Scope abstraction ensures consistency, thread safety, and predictable cleanup across the
framework.

---

## Problem Statement

**Core Question**: How should the framework manage dependency lifecycles to support both global
sharing and request isolation?

### First-Principles Requirements - Invariants

- **Lifecycle consistency**: Each dependency follows a declared scope.
- **Isolation**: Request scope does not leak across concurrent executions.

### Functional Requirements

- Support Singleton, Transient, Request, and Session scopes.
- Provide predictable cleanup and resource release.
- Remain compatible with async context propagation.
- Scope binds to a specific registry version; switching versions requires a new Scope or explicit
  reset.
- Scope storage uses MapBackend with Copy-on-Write for safe concurrent reads.
- Request scope has explicit enter/exit to avoid context leaks.
- Session scope supports explicit enter/exit and clear_session for tenant or user lifecycle resets.

**Continued**:

- Lifecycle cleanup must support explicit scope exit hooks and resource disposal.

### Assumptions

- **Process-local scopes**: Scopes are not shared across processes or hosts.
- **Task isolation**: Request scope aligns to async task boundaries via contextvars.
- **Session semantics**: Session scope aligns to tenant/user lifecycle and may span multiple
  requests.
- **Version discipline**: Scope version mismatch is treated as a framework error.

### Non-Goals

- **Distributed scope**: No cross-process or cross-host scope propagation.
- **Implicit cleanup**: Resource disposal is explicit (context manager or hooks).
- **Global scope mutation**: No global overrides that bypass ScopeManager.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Context Isolation**: Request scope uses stdlib `contextvars`; retired compatibility-lane
  backport notes remain in [ADR-008](adr-008-backports-integration.md) as historical context.
- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).
- **Immutability**: Core DI components follow [ADR-001](adr-001-immutability.md); MapBackend
  selection/semantics follow [ADR-029](adr-029-mapbackend-strategy.md).
- **Thread Safety**: Scope write paths follow [ADR-012](adr-012-thread-safety.md).
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../../pyproject.toml).

**Continued**:

- **Dependency reuse**: Prefer stdlib and admitted packages listed in
  [`pyproject.toml`](../../../../pyproject.toml) (no custom context stacks).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: ScopeManager manages four scopes with explicit semantics.

| Scope     | Lifetime           | Typical Usage          | Mechanism             |
| --------- | ------------------ | ---------------------- | --------------------- |
| Singleton | Process-wide       | Shared config, clients | Process cache + lock  |
| Transient | Per resolve        | Stateless services     | No caching            |
| Request   | Per request/task   | Context-bound services | contextvars isolation |
| Session   | Per tenant/session | User or tenant state   | contextvars isolation |

**Notes**:

- Scope is version-bound; avoid mixed-version instances by requiring a new Scope or explicit reset
  on version changes.
- Scope storage uses [MapBackend][implementation-backend-implementation]
  ([ADR-029](adr-029-mapbackend-strategy.md)) and replaces the internal map on writes
  (Copy-on-Write).
- Request scope is managed via context manager APIs that reset ContextVar tokens on exit.
- Session scope mirrors Request semantics with explicit enter/exit and a `clear_session()` reset for
  tenant lifecycle changes.
- Scope exit calls cleanup hooks and disposes resources that implement `close()` or context manager
  protocols.

---

## Rationale

### Separate Scope Classes

- **Strengths**: Explicit separation.
- **Constraints**: Higher complexity and switching overhead.

### Unified ScopeManager - Selected

- **Strengths**: Single entry point and consistent lifecycle rules.
- **Constraints**: Requires clear documentation for scope semantics.

---

## Selection Guidance

1. Shared, long-lived dependencies -> Singleton.
1. Stateless services -> Transient.
1. Request or task scoped resources -> Request.
1. Tenant or user session data -> Session.

### Derivation Steps - From Invariants to Design

1. Lifecycle consistency -> define Singleton/Transient/Request.
1. Isolation invariant -> Request uses Python 3.12 stdlib `contextvars`.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 ScopeManager["ScopeManager"]:::core
 MapStore["MapBackend store"]:::core
 Context["contextvars"]:::core
 ScopeManager --> MapStore
 ScopeManager --> Context
 end
 subgraph User["User layer"]
 direction TB
 Business["Business objects"]:::user
 Requests["Request handlers"]:::user
 end
 Requests --> ScopeManager
 ScopeManager --> Business
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: ScopeManager is the only access point to scoped instances; user code never
manipulates scope storage directly.

---

## Impact Assessment

### Advantages

- **Clarity**: Lifecycle rules are explicit and testable.
- **Isolation**: Request data does not leak across concurrent runs.

### Risks and Mitigations

| Risk                  | Impact                              | Level  | Mitigation                                 |
| --------------------- | ----------------------------------- | ------ | ------------------------------------------ |
| Scope context leakage | Request/session state crosses tasks | Medium | `contextvars` token reset on scope exit    |
| Misused scope         | Resource leaks                      | Medium | Documentation and cleanup hooks            |
| Version mixing        | Inconsistent instances              | Medium | Scope version binding + explicit reset API |

---

## Alternatives

| Option                 | Assessment                 | Conclusion  |
| ---------------------- | -------------------------- | ----------- |
| Separate scope classes | More moving parts          | Not adopted |
| Decorator-based scope  | Hard to switch dynamically | Not adopted |

---

## References

- **[ADR-001](adr-001-immutability.md)**: Immutability for core data structures
- **[ADR-029](adr-029-mapbackend-strategy.md)**: MapBackend strategy and diagnostics
- **[ADR-008](adr-008-backports-integration.md)**: Retired runtime-backport boundary
- **[ADR-012](adr-012-thread-safety.md)**: Thread safety strategy
- **[ADR-032](adr-032-python-portability-boundary.md)**: Python portability boundary

---

## Appendix

### Design Prototypes - Representative Examples

#### ScopeManager Sketch - Illustrative Only

```python
from contextlib import contextmanager
from contextvars import ContextVar
from threading import Lock
from typing import Any, Optional

import attrs
from di_effect_core.runtime.maps.backend import map_backend
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.scope.context import ScopeContext


@attrs.frozen
class SessionToken:
    _state: "_SessionState" = attrs.field(alias="_state")

    @property
    def scope(self) -> ScopeContext:
        return self._state.scope


@attrs.mutable
class _SessionState:
    scope: ScopeContext


_current_request_scope: ContextVar[Optional[ScopeContext]] = ContextVar(
    "request_scope",
    default=None,
)
_current_session_scope: ContextVar[Optional[_SessionState]] = ContextVar(
    "session_scope",
    default=None,
)


class ScopeManager:
    def __init__(self, version_id: int) -> None:
        self._version_id = version_id
        self._singletons = map_backend()
        self._lock = Lock()

    def assert_version(self, version_id: int) -> None:
        if version_id != self._version_id:
            raise ContractError("Scope version mismatch")

    def new_session(self, **bindings: Any) -> SessionToken:
        parent_state = _current_session_scope.get()
        parent_scope = parent_state.scope if parent_state else None
        scope_context = ScopeContext(_parent=parent_scope)
        for key, value in bindings.items():
            scope_context = scope_context.set(key, value)
        return SessionToken(_SessionState(scope=scope_context))

    @contextmanager
    def bind_session(self, token: SessionToken) -> Any:
        token_var = _current_session_scope.set(token._state)
        try:
            yield token._state.scope
        finally:
            _current_session_scope.reset(token_var)

    def clear_session(self, token: Optional[SessionToken] = None) -> None:
        state = token._state if token is not None else _current_session_scope.get()
        if state is None:
            return
        state.scope = ScopeContext()
```

Notes:

- Request scope uses Python 3.12 stdlib `contextvars`.
- Session scope is bound explicitly via SessionToken for cross-thread sharing.
- Scope binds to a version; new versions require a new Scope or explicit reset.

#### Request Scope Context Manager - Illustrative Only

```python
from contextlib import contextmanager
from typing import Any


@contextmanager
def request_scope(scope_manager: Any, **bindings: Any) -> Any:
    with scope_manager.enter_scope(**bindings) as scope_context:
        yield scope_context


@contextmanager
def session_scope(scope_manager: Any, **bindings: Any) -> Any:
    token = scope_manager.new_session(**bindings)
    with scope_manager.bind_session(token):
        try:
            yield
        finally:
            scope_manager.clear_session(token)
```

Notes:

- Always reset ContextVar tokens to avoid leaking request state.
- Use this helper inside async task boundaries to keep request scope isolated.
- Session scope uses explicit session tokens so threads can opt in to sharing.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                  | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | ------------------------------------------------ | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 2.3     | 2026-02-19 | Clarified    | Document session tokens for explicit propagation | Narrows interpretation without expanding decision authority.       | [Decision](#decision) + [Rationale](#rationale)                         |
| 2.2     | 2026-01-26 | Amended      | Centralize ADR budget targets in BENCHMARK_SPEC  | Changes active ruling while preserving the decision identity.      | [Performance and Stability Targets](#performance-and-stability-targets) |
| 1.0     | 2026-01-21 | Accepted     | Initial scope model                              | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[implementation-backend-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
