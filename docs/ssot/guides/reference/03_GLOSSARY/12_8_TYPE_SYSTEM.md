# 8. Type System

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_GLOSSARY.md](../03_GLOSSARY.md)

### 8.1 Generic Types - single-letter scheme

> **Core**: R = Requirement, E = Error, T = Type (initial-letter convention)

| Term  | Meaning                   | Notes                  |
| ----- | ------------------------- | ---------------------- |
| **R** | dependency type (generic) | initial of Requirement |
| **E** | error type (generic)      | initial of Error       |
| **T** | value type (generic)      | initial of Type        |

**Standard signatures**: `Effect[R, E, T]` | `Result[E, T]` | `Computation[R, E, T]`

**Rationale**: (1) matching initials (2) FP tradition (Haskell/Scala/Rust) (3) concise (4)
separation of type/value (R vs ctx). v2.2 deprecated the multi-letter Ctx scheme. **See** FAQ Q8,
ADR-002

**Type-level vs value-level**: R is the generic type; ctx is the runtime value. **See** FAQ Q2,
Section 2.4

**Example**:

```python
# Type definition
from typing import Callable, Generic, TypeVar, Any
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success

R = TypeVar("R")
E = TypeVar("E")
T = TypeVar("T")


class Database:
    def find_user(self, user_id: int) -> Any:
        return User(user_id)


class UserNotFound(Exception):
    pass


class User:
    def __init__(self, user_id: int) -> None:
        self.user_id = user_id


# Type definition
class Effect(Generic[R, E, T]):
    _run: Callable[[R], Result[E, T]]


# Usage
def get_user(id: int) -> Effect[Database, UserNotFound, User]:
    def _run(ctx: Database) -> Result[UserNotFound, User]:  # ctx is runtime value of R
        return Success(ctx.find_user(id))

    return Effect(_run)
```

**Reference**: ADR-002

---
