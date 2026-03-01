# Code Blocks

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Design Document Style Guide](../01_DESIGN_STYLE_GUIDE.md)

## Basic Rules

- Always specify a language: `python`, `typescript`, `java`.
- Add comments for key lines.
- Keep within 100 lines.
- Use 4 spaces for indentation.
- Python examples follow
  [Guidelines: Context + Rationale (Docs Mirror)](../../../../rules/guidelines/context_rationale.md#31-code-standards).

### Code Example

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
