# 5. Code Blocks

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_DESIGN_STYLE_GUIDE.md](../01_DESIGN_STYLE_GUIDE.md)

### 5.1 Basic Rules

- Always specify a language: `python`, `typescript`, `java`.
- Add comments for key lines.
- Keep within 100 lines.
- Use 4 spaces for indentation.
- Python examples follow
  [context_rationale.md](../../../rules/guidelines/context_rationale.md#31-code-standards).

### 5.2 Code Example

```python
# Example: flat_map implementation for Effect
from typing import Callable, Generic, TypeVar

R = TypeVar("R")
S = TypeVar("S")


class Effect(Generic[R]):
    def __init__(self, fn: Callable[[], R]) -> None:
        self._fn = fn

    def flat_map(self, f: Callable[[R], "Effect[S]"]) -> "Effect[S]":
        """Compose Effect values."""
        return Effect(lambda: f(self._fn())._fn())
```

---
