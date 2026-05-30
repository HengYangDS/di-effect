# Project Example Snippets

Compact shapes for recognition only. Do not copy paths, identifiers, or full snippets from this
file; use the [SSOT Reference Map](ssot-reference-map.md) and existing owner modules for real
imports.

---

## Contract

| Field     | Resolution                                                                                                                                  |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [Implementation Reference](../decision/implementation-reference.md), [Context and Rationale](../decision/context-rationale.md), and owners. |
| Trigger   | A reader needs to recognize a pattern shape after the decision page has selected the pattern.                                               |
| Action    | Treat snippets as reference-only recognition aids; resolve real imports, names, paths, and contracts from owner modules.                    |
| Evidence  | Focused tests, type/lint gates, owner-module references, guideline link check, and bundle check.                                            |
| Stop      | Copying snippet identifiers as authority, adding example-only APIs, stale pattern owner link, or no implementation proof.                   |

---

## Snippets

### Protocol vs ABC

Use a `Protocol` for replaceable capability contracts. Use an ABC only when shared implementation is
part of the contract.

```python
class Serializable(Protocol):
    def to_mapping(self) -> Dict[str, object]: ...
```

### Composition Over Inheritance

Use small injected behaviors instead of deep class trees.

```python
class ReportBuilder:
    def __init__(self, renderer: Renderer, sink: Sink) -> None:
        self._renderer = renderer
        self._sink = sink
```

### Strategy Pattern

Use when multiple algorithms share one contract and are selected by data or config.

```python
class CastStrategy(Protocol):
    def can_cast(self, value: object, target: type) -> bool: ...
    def cast(self, value: object, target: type) -> object: ...
```

### Observer Pattern

Use hooks/events when publishers must not depend on subscribers.

```python
class EventHooks:
    def on_failure(
        self, error: BaseException, context: Mapping[str, object]
    ) -> None: ...
```

### Adapter Pattern

Normalize third-party or legacy shapes at the boundary; keep domain code canonical.

```python
class SourceAdapter:
    def __init__(self, source: object) -> None:
        self._source = source
```

### DI 3-Layer Model

- Protocol layer: compile-time capability contract.
- Hook layer: runtime extension surface.
- Optional dependency layer: private dependency handles and explicit availability checks.

### Dependency Markers

Use explicit DI marker semantics at boundaries:

```python
class Service:
    def __init__(self, repo: Inject[Repository], limit: Param[int]) -> None:
        self._repo = repo
        self._limit = limit
```

### Lazy Cycle Break

Use lazy injection only for real cycles involving injected dependencies; do not use it for `Param`,
`Value`, or `ConfigKey`.

### Core Runtime Contracts

- Handlers return `Result`.
- Effects and injectors return `Result`.
- Business failure travels through `Result.failure`.
- Framework/programming failure raises at the boundary.

### Naming Conventions

| Shape             | Rule                                     |
| ----------------- | ---------------------------------------- |
| variable/function | `snake_case`                             |
| class             | `PascalCase`                             |
| constant          | `UPPER_SNAKE_CASE`                       |
| private symbol    | leading `_`                              |
| protocol          | capability adjective or `<Noun>Strategy` |

### Module Structure

```python
"""Single responsibility summary."""

# ============================================================================
# Imports
# ============================================================================

# ============================================================================
# Types and Constants
# ============================================================================

# ============================================================================
# Public API
# ============================================================================

# ============================================================================
# Private Helpers
# ============================================================================
```

### Docstring Format

```python
def calculate_total(items: Sequence[Item]) -> Decimal:
    """Return the total amount for validated items.

    Args:
        items: Validated items to total.

    Returns:
        Total amount.
    """
```

### Type System

- Shared TypeVars come from the registry.
- `ParamSpec` preserves decorator signatures.
- `@overload` models alternate call signatures.
- `Literal` restricts finite mode strings.
- `TYPE_CHECKING` prevents runtime cycles.

### Context Managers

```python
with path.open("w", encoding="utf-8", newline="\n") as stream:
    stream.write(text)
```

### Attrs

Use the project attrs wrapper for public data holders.

```python
@frozen
class Point:
    x: float
    y: float
```

### EAFP vs LBYL

- Default: EAFP at normal call frequency.
- Hot path: LBYL after profiling shows exception cost.

### Caching

- Use the project cache helper for pure bounded-domain functions.
- Use bounded `lru_cache(maxsize=N)` for larger domains.

### Memory Optimization

- `__slots__` for many instances.
- Generators for large one-pass streams.
- Persistent maps for versioned immutable state.

### MapBackend

Use the project MapBackend boundary. Do not import backend packages at call sites.

### Async Design

- Async: network, file, database, and other I/O concurrency.
- Workers/processes: CPU-bound work.

### Performance Profiling

- CPU: `cProfile`/`pstats`.
- Memory: `tracemalloc`.
- Store profiling output under `var/`.
