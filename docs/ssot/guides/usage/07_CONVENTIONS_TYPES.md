# Core Code Examples - Conventions & Types

- **Document version**: 2.0
- **Last Updated**: 2026-02-20
- **Purpose**: Naming conventions and advanced type system examples
- **Status**: Active
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)
- **Parent**: [CODE_EXAMPLES Index](01_CODE_EXAMPLES.md)

______________________________________________________________________

## Document Navigation

- **Previous**: [06 Optimization & Error Handling](06_OPTIMIZATION_ERROR.md)
- **Next**: [08 Application Patterns](08_APPLICATION_PATTERNS.md)
- **Parent**: [CODE_EXAMPLES Index](01_CODE_EXAMPLES.md)

______________________________________________________________________

## 9. Naming Conventions Examples

### 9.1 Standard Terminology Mapping

- **Example ID**: `NAMING-001`
- **Document references**: guides/reference/03_GLOSSARY.md

| Concept         | Standard term     | Forbidden usage                    |
| --------------- | ----------------- | ---------------------------------- |
| Monad flat_map  | `flat_map`        | chain, flatMap, >>=                |
| Scope level     | `Scope.REQUEST`   | Scope.SCOPED, scoped               |
| Lazy evaluation | `lazy evaluation` | deferred computation               |
| Injector        | `Injector`        | DI framework, dependency container |

```python
# Correct
from di_effect_core.runtime.effect import Effect

effect = Effect.pure(1)
effect.flat_map(lambda x: Effect.pure(x * 2))

# Incorrect (avoid)
effect.flatMap(lambda x: Effect.pure(x * 2)) # Non-standard alias
```

______________________________________________________________________

## 10. Advanced Type System Examples

### 10.1 Centralized TypeVar Management

- **Example ID**: `TYPEVAR-001`
- **Document references**: core/02/02_ADVANCED_TYPES.md Section 5.1.1, core/05/01_IMPLEMENTATION_GUIDE.md Appendix B

```python
# Correct: import centralized TypeVars from types.py
from di_effect_core.types import R, E, T, E_contra, T_contra
from typing import TypeVar, Generic, Callable
from di_effect_core.result.core import Result

U = TypeVar('U')
V = TypeVar('V')

# Contravariant callbacks (inputs only)
ErrorHandler = Callable[[E_contra], None]
ValueConsumer = Callable[[T_contra], None]

class Effect(Generic[R, E, T]):
    """Effect - explicit ctx + Result composition (core TypeVars are invariant by default)."""
    def __init__(self, fn: Callable[[R], Result[E, T]]) -> None:
        self._fn = fn

    def map(self, f: Callable[[T], U]) -> 'Effect[R, E, U]':
        return Effect(lambda ctx: self._fn(ctx).map(f))

def compose(f: Callable[[U], V], g: Callable[[V], T]) -> Callable[[U], T]:
    """Function composition using local TypeVars U, V, T."""
    return lambda x: g(f(x))

# Incorrect: local definitions of core TypeVars (violates central registry)
# R = TypeVar('R') # Do not do this; use R from types.py
```

**Why centralized**:

1. **Consistency**: all modules share the same TypeVar definitions
1. **Variance alignment**: consistent variance decisions across modules
1. **Maintainability**: naming and variance strategies are centralized
1. **Automated checks**: pre-commit hooks can detect violations

### 10.2 Variance Decision Rules

- **Example ID**: `VARIANCE-001`
- **Document references**: core/02/02_ADVANCED_TYPES.md Section 5.1.1

```python
from di_effect_core.types import T, E_contra
from typing import Generic, Callable

# Scenario 1: parameter + return -> invariant T (default, safest)
class Processor(Generic[T]):
    def process(self, data: T) -> T:
        return data

# Scenario 2: callback input only -> use *_contra
ErrorHandler = Callable[[E_contra], None]

# Decision rules (conservative):
# - Default: invariant T for public core types
# - Callback input: use *_contra
# - Covariant: only in local, read-only protocol views (keep out of public API)
```

**Conservative variance strategy**:

- **Default**: invariant (safest for most scenarios)
- **Contravariant**: only for callback inputs (E_contra/T_contra)
- **Covariant**: only in local read-only protocol views (avoid public API pollution)

______________________________________________________________________

## Document Navigation

- **Previous**: [06 Optimization & Error Handling](06_OPTIMIZATION_ERROR.md)
- **Next**: [08 Application Patterns](08_APPLICATION_PATTERNS.md)
- **Parent**: [CODE_EXAMPLES Index](01_CODE_EXAMPLES.md)

______________________________________________________________________

## Example ID Index

This module contains the following Example IDs:

- `NAMING-001`: Standard Terminology Mapping
- `TYPEVAR-001`: Centralized TypeVar Management
- `VARIANCE-001`: Variance Decision Rules

______________________________________________________________________

## Version History

| Version | Date       | Changes                                                              |
| ------- | ---------- | -------------------------------------------------------------------- |
| 2.0     | 2026-02-20 | Split from main CODE_EXAMPLES.md; improved formatting and navigation |
| 1.5     | 2026-02-01 | Original content from unified CODE_EXAMPLES.md                       |

______________________________________________________________________

## Maintenance

**Document owner**: DI+Effect framework team
**Review cadence**: Required before every release
