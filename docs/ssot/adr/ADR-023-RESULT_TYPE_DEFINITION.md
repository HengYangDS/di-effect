# ADR-023: Result Type Definition

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Updated**: 2026-01-26
- **Latest Version**: 4.8
- **Scope**: Core (di-effect-core)
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR governs the Result algebra, explicit error boundaries, and observability semantics; user code and plugins are out of scope.
>
> **Ops Note**: Logging uses `di_effect_core.serde.safe_encode` (ADR-026); if unavailable, fall back to safe string rendering.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Start from first-principles invariants; do not treat existing code as authority.

______________________________________________________________________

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
- [Version History](#version-history)

______________________________________________________________________

## Background

di-effect-core is a framework kernel that must keep failure semantics explicit, composable, and auditable for enterprise use. Exceptions are not values and therefore do not compose; they are also hard to analyze in static typing and hard to observe reliably in production.

A Result algebra turns failures into values, enabling deterministic composition, type-driven reasoning, and structured observability. To preserve correctness, exception capture must be explicit and separated from core composition.

______________________________________________________________________

## Problem Statement

**Core Question**: How do we define a Result type that is mathematically sound, logically composable, and operationally safe while keeping exception boundaries explicit and performance stable?

### First-Principles Requirements - Invariants

- **Semantic invariant**: Result is a disjoint, tagged sum type with exactly one active branch (success or failure).
- **Behavioral invariant**: Composition must not implicitly capture exceptions; failure must short-circuit deterministically.
- **Closure invariant**: Only Success and Failure are valid constructors; type-level unions do not define the algebra.

### Functional Requirements

- **Typed branches**: Success and Failure must be explicit and typed.
- **Composition laws**: map/flat_map/or_else must support Functor/Monad reasoning.
- **Explicit boundary**: exception capture is opt-in via a Safe API or attempt primitive.
- **Safe boundary semantics**: Safe API captures Exception by default; optional exception filters are explicit and narrow the error type only when requested.
- **Closed hierarchy**: Result is a closed hierarchy by design; external subclassing is not part of the contract.
- **Explicit constructors**: core construction uses Success/Failure and Result.success/failure; no short aliases in core.
- **No implicit truthiness**: Result does not define **__bool__** to avoid implicit control flow.

**Continued**:

- **Total elimination**: fold provides explicit deconstruction without implicit branching.
- **Observability**: tracing and audit metadata must persist immutably and merge predictably.
- **Safe logging**: structured logging must never throw, with redaction support.
- **Metadata limits**: metadata size and key counts are bounded to prevent unbounded growth.
- **Error chain**: capture cause/context for diagnostics with cycle and depth limits.
- **Partial extraction**: unwrap/expect are explicit boundary-only tools, not a default control flow.
- **Boundary exception type**: unwrap/expect raise UnwrapError that carries the halted Result for audit and diagnostics.

**Continued**:

- **Batch behavior**: sequence and traverse are fail-fast; accumulation is an extension.
- **Value semantics**: metadata participates in equality and hashing when components are hashable.

### Assumptions

- **Error domain**: operational errors are modeled as Exception subclasses.
- **Metadata shape**: metadata is shallow key/value context suitable for logs.
- **Encoding**: metadata values are JSON-safe or safe-encodable.

### Non-Goals

- **Async Result**: asynchronous variants are defined outside the core.
- **Error accumulation**: validated or collect-all semantics are separate extensions.
- **Wire protocols**: stable serialization formats are handled at the application boundary.
- **BaseException capture**: system-exit conditions remain outside the error channel.
- **Typing.Union as SSOT**: a Union alias is not a semantic definition of Result.
- **Convenience combinators**: map_or/map_or_else, apply, swap (only for Exception-valued Success), zip/zip_with, ensure, and inspect_success/inspect_failure live in `di_effect_core.result.extensions` (see ADR-024).
- **Do-notation**: generator-based do-notation is out of scope; it requires type-checker plugin support.

### Performance and Stability Targets

**Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets). This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in `tox.ini` `envlist` (see [tox.ini](../../../tox.ini)).
- **Backports**: typing_extensions is allowed and preferred for advanced typing.
- **Project Standard**: Use di_effect_compat.attrs.frozen with slots; no dataclasses; follow [guidelines.md](../../rules/guidelines.md).
- **Error Type**: E is bound to Exception (not BaseException); Safe API catches Exception or an explicit subset only.
- **TypeVar Policy**: Must follow ADR-009 TypeVar Registry and naming conventions.
- **Safe Encoder**: Safe encoding contract and adapters are SSOT in ADR-026; Result logging uses `di_effect_core.serde.safe_encode`.
- **Result Representation**: Result is a closed hierarchy; typing.Union may be used locally for narrowing but is not the definition.

**Continued**:

- **Dependency reuse**: Prefer mature packages in `pyproject.toml`; avoid bespoke frameworks.
- **Dependency Versions**: Version ranges are SSOT in [pyproject.toml](../../../pyproject.toml) and lock files.
- **SSOT**: Compatibility and dependency policy are defined in `tox.ini` and `pyproject.toml`; this ADR only references them.

______________________________________________________________________

## Decision

**Selected Approach**: Result Core (Exact API) with explicit Safe API boundary and a safe log encoder contract.

### Key Properties Coverage

| Invariant             | How the design guarantees it                  |
| --------------------- | --------------------------------------------- |
| Sum type semantics    | Two explicit branches with mutual exclusivity |
| Explicit boundary     | Core composition does not catch exceptions    |
| Deterministic failure | Failure short-circuits in O(1)                |
| Safe logging          | Safe encoder and redaction defaults           |

### Key Object Mapping - SSOT

| Component   | Data Structure                              | Rationale                                       |
| ----------- | ------------------------------------------- | ----------------------------------------------- |
| Result Core | Closed hierarchy (Result, Success, Failure) | Algebraic correctness and composability         |
| Exact API   | Core combinators (no capture)               | Transparency, lawfulness, and minimal overhead  |
| Safe API    | Explicit boundary layer                     | Opt-in exception capture without polluting core |
| Metadata    | Immutable tracing/audit context maps (PMap) | Observability with predictable merge semantics  |
| Error Chain | Cause/context traversal                     | Diagnostic fidelity with cycle guard            |
| Log Encoder | Safe serialization contract                 | Logging must never throw                        |

**Notes**:

- Metadata merge is shallow and right-biased across tracing and audit contexts.
- Metadata participates in equality and hashing when components are hashable; value-only comparisons are an explicit opt-in outside the core.
- Redaction applies to metadata only; value/error payloads are never redacted by the core.
- Safe encoder contract is defined in ADR-026; Result logging delegates to `di_effect_core.serde.safe_encode`.
- Naming convention is T for current value, U/V for mapped values, E for error, F for mapped error. A/B are reserved for theoretical laws only.
- typing.Union is a convenience for local type narrowing, not a semantic definition.
- Core naming avoids short aliases (ok/err); explicit constructors are required for auditability.

**Continued**:

- Error channel policy is defined in ADR-028; framework errors only enter Result via explicit boundary APIs.

### Core API Surface - SSOT

- **Constructors**: `Result.success(value, *, tracing=None, audit=None)`, `Result.failure(error, *, tracing=None, audit=None)`, `Success(...)`, `Failure(...)`.
- **Predicates**: `is_success()`, `is_failure()`.
- **Exact combinators**: `map`, `flat_map`, `map_error`, `or_else`, `fold` (exact combinators never capture exceptions).
- **Batch combinators**: `sequence(results)`, `traverse(items, f)` (fail-fast; accumulation is not part of core).
- **Diagnostics and observability**: `error_chain`, `with_tracing`, `with_audit`.

### Boundary APIs - SSOT

- **Exception capture**: `attempt(...)` and `safe(exceptions=...)` in `di_effect_core.result.safe`.
- **Safe combinators**: `map_safe(result, f, exceptions=...)` and `flat_map_safe(result, f, exceptions=...)` in `di_effect_core.result.safe`.
- **Explicit extraction**: `unwrap()` and `expect(message)` are boundary-only and must not be used for control flow.
- **Boundary exception**: UnwrapError includes the halted Result instance for audit and debugging.
- **Safe logging**: `to_log_dict(...)` in `di_effect_core.result.logging`, delegating to `di_effect_core.serde.safe_encode` (ADR-026).

### Metadata Merge Rules - SSOT

- `map` / `map_error`: preserve tracing and audit metadata unchanged.
- `flat_map` / `or_else`: merge caller metadata with returned Result metadata (right-biased).
- `sequence` / `traverse`: merge metadata in iteration order (right-biased).
- `with_tracing` / `with_audit`: merge provided keys into existing metadata (right-biased).

______________________________________________________________________

## Rationale

### Exceptions Only

- **Strengths**: Minimal API surface.
- **Constraints**: Not composable, not type-directed, hard to audit and test.

### Implicit Exception Capture in map/flat_map

- **Strengths**: Convenience for callers.
- **Constraints**: Breaks algebraic transparency and hides error boundaries.

### Schema-Driven Serialization - pydantic/marshmallow

- **Strengths**: Strong validation and rich ecosystems.
- **Constraints**: Heavy dependency footprint and not aligned with lightweight log safety; pydantic v2 does not support Python 3.6.

### Typing.Union as Result Definition

- **Strengths**: Short annotations and convenient narrowing.
- **Constraints**: Lacks constructor control and disjoint-tag semantics; cannot serve as the algebraic definition.

### Short Aliases - ok/err

- **Strengths**: Concise call sites.
- **Constraints**: Implicit semantics in enterprise code review; reduced searchability and higher onboarding cost.

### Explicit Result Core + Safe API + Safe Encoder - Selected

- **Strengths**: Clear boundaries, composability, safe observability, and stable enterprise audit paths.
- **Constraints**: Requires explicit opt-in when capturing exceptions; schema validation stays at the boundary.
- **Serde module**: Safe encoder contract lives in ADR-026 and is used by Result logging.

______________________________________________________________________

## Selection Guidance

### Decision Tree

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Use Result]) --> Capture{Capture errors?}
 Capture -->|Yes| Safe[Use Safe API]
 Capture -->|No| Exact[Exact combinators]
 Safe --> Log{Need logs?}
 Exact --> Log
 Log --> Encoder[Use safe encoder]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class Encoder,Exact,Safe step
 class Capture,Log decision
 class Start terminal
```

### Derivation Steps - From Invariants to Design

1. Sum type invariant -> explicit Success and Failure branches only.
1. Explicit boundary invariant -> no implicit capture in core combinators.
1. Observability requirement -> immutable metadata and safe log encoding.
1. Closure invariant -> closed hierarchy with explicit constructors.
1. Enterprise safety -> metadata-aware equality and audit-safe logging defaults.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Result Core"]
 direction TB
 C1["Success/Failure"]:::core
 C2["Core Combinators"]:::core
 C1 --- C2
 end
 subgraph Boundary["Boundary Layer"]
 direction TB
 B1["Safe API"]:::boundary
 B2["Safe Log Encoder"]:::boundary
 B1 --- B2
 end
 subgraph User["User Layer"]
 direction TB
 U1["Domain Errors"]:::user
 U2["App Protocols"]:::user
 U1 --- U2
 end
 Core --> Boundary --> User
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
 style Core fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
 style Boundary fill:#f5f3ff,stroke:#e9d5ff,stroke-width:1px,color:#0f172a
 style User fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
```

**Isolation Mechanism**: Core composition remains exception-transparent; Safe API is the only capture boundary.

______________________________________________________________________

## Impact Assessment

### Advantages

- **Composability**: Algebraic laws are preserved in core operations.
- **Transparency**: Exception capture is explicit and reviewable.
- **Operational safety**: Logging is safe by default and supports redaction.

### Risks and Mitigations

| Risk               | Impact                          | Level  | Mitigation                                   |
| ------------------ | ------------------------------- | ------ | -------------------------------------------- |
| Misuse of Safe API | Boundary becomes implicit       | Medium | Document boundary rules and review checklist |
| Metadata misuse    | Overloaded or sensitive context | Medium | Redaction policy and size limits             |
| Error chain noise  | Overly large diagnostics        | Low    | Depth limit and cycle guard                  |

### Performance Conclusion

No performance checks yet. Targets are defined in "Performance and Stability Targets" and enforced at implementation stage.

**Acceptance**: Implementation stage only.

1. Benchmarks for map/flat_map/fold/sequence and safe.attempt meet targets on CI baselines.
1. Safe log encoding never raises and preserves redaction behavior.
1. Metadata merge rules are verified with property tests across Success/Failure mixes.
1. Functor/Monad law checks pass for core combinators.

______________________________________________________________________

## Alternatives

| Option            | Assessment                    | Conclusion  |
| ----------------- | ----------------------------- | ----------- |
| Exceptions only   | Not composable, not typed     | Not adopted |
| Implicit capture  | Breaks algebraic transparency | Not adopted |
| Heavy schema libs | Excessive dependency cost     | Not adopted |

______________________________________________________________________

## References

- **ADR-001**: Immutability for core data structures
- **ADR-009**: TypeVar governance and naming policy
- **ADR-024**: Result extensions and optional combinators
- **ADR-026**: Serde safe encoding contract
- **ADR-028**: Error channel policy
- Rust Result and Haskell Either (conceptual references)
- PEP 484: Type Hints

______________________________________________________________________

## Appendix

### A. Design Prototypes - Illustrative Only

**Notes**: Prototypes illustrate boundary separation and naming; they are not authoritative.

#### A1. Core sum type - exact combinators

```python
from di_effect_compat.attrs import frozen, field, evolve
from abc import ABC, abstractmethod
from typing import Any, ClassVar, Generic, TypeVar
from typing_extensions import final
from pyrsistent import pmap
from pyrsistent.typing import PMap

from di_effect_core.types import E, T

F = TypeVar('F', bound=Exception)
U = TypeVar('U')

def _merge(left: PMap[str, object], right: PMap[str, object]) -> PMap[str, object]:
    return left.update(right)

class Result(ABC, Generic[E, T]):
    __slots__ = ()
    _sealed: ClassVar[bool] = False

    def __init_subclass__(cls, **kwargs: Any) -> Any:
        if Result._sealed:
            raise TypeError('Result is sealed')
        super().__init_subclass__(**kwargs)

    @abstractmethod
    def is_success(self) -> bool:
        raise NotImplementedError

    def is_failure(self) -> bool:
        return not self.is_success()

    def with_tracing(self, data: PMap[str, object]) -> 'Result[E, T]':
        return evolve(self, tracing_context=_merge(self.tracing_context, data))

    def with_audit(self, data: PMap[str, object]) -> 'Result[E, T]':
        return evolve(self, audit_metadata=_merge(self.audit_metadata, data))

@final
@frozen(slots=True)
class Success(Result[E, T]):
    value: T
    tracing_context: PMap[str, object] = field(factory=pmap, converter=pmap)
    audit_metadata: PMap[str, object] = field(factory=pmap, converter=pmap)

    def is_success(self) -> bool:
        return True

@final
@frozen(slots=True)
class Failure(Result[E, T]):
    error: E
    tracing_context: PMap[str, object] = field(factory=pmap, converter=pmap)
    audit_metadata: PMap[str, object] = field(factory=pmap, converter=pmap)

    def is_success(self) -> bool:
        return False

Result._sealed = True

```

Continued (combinators):

```python
from typing import Callable, Iterable, List, TypeVar, cast
from di_effect_compat.attrs import evolve
from pyrsistent import pmap
from pyrsistent.typing import PMap
from di_effect_core.types import E, T
from di_effect_core.result.core import Result, Success, Failure

F = TypeVar('F', bound=Exception)
U = TypeVar('U')

def _merge(left: PMap[str, object], right: PMap[str, object]) -> PMap[str, object]:
    return left.update(right)
def map_result(result: Result[E, T], f: Callable[[T], U]) -> Result[E, U]:
    if isinstance(result, Success):
        return Success(
            f(result.value),
            tracing_context=result.tracing_context,
            audit_metadata=result.audit_metadata,
        )
    return cast(Result[E, U], result)

def map_error_result(result: Result[E, T], f: Callable[[E], F]) -> Result[F, T]:
    if isinstance(result, Failure):
        return Failure(
            f(result.error),
            tracing_context=result.tracing_context,
            audit_metadata=result.audit_metadata,
        )
    return cast(Result[F, T], result)

def flat_map_result(result: Result[E, T], f: Callable[[T], Result[E, U]]) -> Result[E, U]:
    if isinstance(result, Success):
        next_result = f(result.value)
        return evolve(
            next_result,
            tracing_context=_merge(result.tracing_context, next_result.tracing_context),
            audit_metadata=_merge(result.audit_metadata, next_result.audit_metadata),
        )
    return cast(Result[E, U], result)

def or_else_result(result: Result[E, T], f: Callable[[E], Result[F, T]]) -> Result[F, T]:
    if isinstance(result, Failure):
        next_result = f(result.error)
        return evolve(
            next_result,
            tracing_context=_merge(result.tracing_context, next_result.tracing_context),
            audit_metadata=_merge(result.audit_metadata, next_result.audit_metadata),
        )
    return cast(Result[F, T], result)

def fold_result(
    result: Result[E, T],
    on_failure: Callable[[E], U],
    on_success: Callable[[T], U],
) -> U:
    if isinstance(result, Success):
        return on_success(result.value)
    return on_failure(result.error)

def sequence(results: Iterable[Result[E, T]]) -> Result[E, List[T]]:
    values: List[T] = []
    tracing = pmap()
    audit = pmap()
    for result in results:
        if isinstance(result, Failure):
            return Failure(
                result.error,
                tracing_context=_merge(tracing, result.tracing_context),
                audit_metadata=_merge(audit, result.audit_metadata),
            )
        values.append(result.value)
        tracing = _merge(tracing, result.tracing_context)
        audit = _merge(audit, result.audit_metadata)
    return Success(values, tracing_context=tracing, audit_metadata=audit)

def traverse(items: Iterable[U], f: Callable[[U], Result[E, T]]) -> Result[E, List[T]]:
    return sequence([f(item) for item in items])
```

#### A2. Safe boundary - Exception capture

```python
from di_effect_compat.attrs import evolve
from typing import Any, Callable, Tuple, Type, TypeVar, cast
from pyrsistent.typing import PMap

from di_effect_core.types import T
from di_effect_core.result.core import Result, Success, Failure

F = TypeVar('F', bound=Exception)
U = TypeVar('U')

def _merge(left: PMap[str, object], right: PMap[str, object]) -> PMap[str, object]:
    return left.update(right)

def attempt(fn: Callable[..., T], *args: Any, **kwargs: Any) -> Result[Exception, T]:
    try:
        return Success(fn(*args, **kwargs))
    except Exception as exc:
        return Failure(exc)

def safe(
    exceptions: Tuple[Type[F], ...] = (Exception,),
) -> Callable[[Callable[..., T]], Callable[..., Result[F, T]]]:
    def decorator(fn: Callable[..., T]) -> Callable[..., Result[F, T]]:
        def wrapper(*args: Any, **kwargs: Any) -> Result[F, T]:
            try:
                return Success(fn(*args, **kwargs))
            except exceptions as exc:
                return Failure(exc)
        return wrapper
    return decorator

def map_safe(
    result: Result[F, T],
    f: Callable[[T], U],
    exceptions: Tuple[Type[F], ...] = (Exception,),
) -> Result[F, U]:
    if isinstance(result, Failure):
        return cast(Result[F, U], result)
    try:
        return Success(
            f(result.value),
            tracing_context=result.tracing_context,
            audit_metadata=result.audit_metadata,
        )
    except exceptions as exc:
        return Failure(
            exc,
            tracing_context=result.tracing_context,
            audit_metadata=result.audit_metadata,
        )

def flat_map_safe(
    result: Result[F, T],
    f: Callable[[T], Result[F, U]],
    exceptions: Tuple[Type[F], ...] = (Exception,),
) -> Result[F, U]:
    if isinstance(result, Failure):
        return cast(Result[F, U], result)
    try:
        next_result = f(result.value)
    except exceptions as exc:
        return Failure(
            exc,
            tracing_context=result.tracing_context,
            audit_metadata=result.audit_metadata,
        )
    return evolve(
        next_result,
        tracing_context=_merge(result.tracing_context, next_result.tracing_context),
        audit_metadata=_merge(result.audit_metadata, next_result.audit_metadata),
    )
```

#### A3. Safe log encoding - delegates to serde

```python
from typing import Dict, Mapping, Set
from di_effect_core.serde.core import safe_encode
from di_effect_core.types import E, T
from di_effect_core.result.core import Result, Success

def to_log_dict(
    result: Result[E, T],
    redact_keys: Set[str],
) -> Dict[str, object]:
    def _redact(metadata: Mapping[str, object]) -> Dict[str, object]:
        if not redact_keys:
            return {k: safe_encode(v) for k, v in metadata.items()}
        return {
            k: '***' if k in redact_keys else safe_encode(v)
            for k, v in metadata.items()
        }

    if isinstance(result, Success):
        return {
            'success': True,
            'value': safe_encode(result.value),
            'tracing': _redact(result.tracing_context),
            'audit': _redact(result.audit_metadata),
        }
    return {
        'success': False,
        'error': safe_encode(result.error),
        'tracing': _redact(result.tracing_context),
        'audit': _redact(result.audit_metadata),
    }
```

Notes:

- Safe encoder contract is defined in ADR-026; `safe_encode` never raises.
- Redaction applies only to metadata, never to value/error payloads.

#### A4. Boundary exception type - UnwrapError

```python
from typing import Any

from di_effect_core.result.core import Result

class UnwrapError(Exception):
    def __init__(self, result: Result[Exception, Any]) -> None:
        super().__init__('UnwrapError')
        self.result = result
```

### B. Algebraic Laws - Textual

- Functor identity: map(id) == id
- Functor composition: map(f) then map(g) == map(g o f)
- Monad left identity: pure(x).flat_map(f) == f(x)
- Monad right identity: m.flat_map(pure) == m
- Monad associativity: (m.flat_map(f)).flat_map(g) == m.flat_map(lambda x: f(x).flat_map(g))

### C. Boundary Rule

Core combinators must never catch exceptions. Exception capture is a separate boundary that returns Failure explicitly.

### D. Metadata and Redaction

- Metadata is shallow key/value context and is immutable once attached.
- Merge is shallow and right-biased.
- Redaction applies only to metadata, never to the success or error payload.

### E. Error Chain Semantics

- Traverse **__cause__** first, then **__context__** when not suppressed.
- Apply cycle detection to prevent loops.
- Enforce a maximum depth to keep logs bounded.

### F. Metadata Limits - Illustrative Only

```python
from typing import Any
MAX_KEYS = 32

def enforce_limits(meta: Any) -> Any:
    if len(meta) <= MAX_KEYS:
        return meta
    return dict(list(meta.items())[:MAX_KEYS])
```

Notes:

- Limit keys and size at the boundary to avoid log bloat.
- Limits are configurable at the application boundary, not in core.

______________________________________________________________________

## Version History

| Version | Date       | Change                                          |
| ------- | ---------- | ----------------------------------------------- |
| 4.8     | 2026-01-26 | Centralize ADR budget targets in BENCHMARK_SPEC |
| 1.0     | 2026-01-21 | Initial Result concept                          |
