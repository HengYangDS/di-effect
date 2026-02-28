# 11. Forbidden Abbreviations

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_GLOSSARY.md](../03_GLOSSARY.md)

### 11.1 Variable Naming

| Full name       | Forbidden abbreviation | Notes           |
| --------------- | ---------------------- | --------------- |
| recursion_stack | rec_stack              | recursion stack |
| configuration   | config, cfg            | configuration   |
| exception       | exc, ex                | exception       |
| argument        | arg                    | argument        |
| parameter       | param                  | parameter       |
| function        | func, fn               | function        |
| index           | idx, i (except loops)  | index           |

**Special exceptions (enterprise terms)**:

- `dep` - dependency (3 chars, symmetric with `ctx`, enterprise standard)
- `ctx` - context (3 chars, enterprise standard)
- `R, E, T` - generic type variables (single-letter initials)

**Allowed exceptions**:

- Loop variables may use `i`, `j`, `k`
- Standard symbols in math formulas (e.g., `x`, `y`, `n`)
- Enterprise framework core terms (above)

**Example**:

```python
# Correct
from typing import TypeVar, Any

R = TypeVar("R")

recursion_stack = []


def load_config() -> Any:
    return {"env": "dev"}


class _Comp:
    dep = {"db": "Database"}


comp = _Comp()
configuration = load_config()

# Correct (enterprise exceptions)
dep = comp.dep  # dep is enterprise standard


def _run(ctx: R) -> Any:  # ctx is enterprise standard
    return ctx


# Incorrect
rec_stack = []
cfg = load_config()

# Allowed exception (loop)
for i in range(10):
    _ = i
```

---
