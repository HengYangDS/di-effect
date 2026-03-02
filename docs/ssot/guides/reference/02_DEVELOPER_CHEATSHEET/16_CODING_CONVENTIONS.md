# Coding Conventions

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

## Naming

```python
from typing import Any
from di_effect_core.types import R, E, T

# Type variables
# R/E/T use centralized registry (import from di_effect_core.types)
TypeVars = (R, E, T)


# Private methods
def _cached_signature() -> Any:  # underscore prefix
    return None


# Magic methods
def __post_init__() -> Any:  # lifecycle
    return None


def __pre_destroy__() -> Any:
    return None
```

### Docstring Format

```python
from typing import Type, TypeVar

T = TypeVar("T")


def resolve(self, dep_type: Type[T]) -> T:
    """Resolve a dependency.

    Args:
        dep_type: Dependency type.

    Returns:
        T: Dependency instance.

    Raises:
        DependencyNotFoundError: Dependency not registered.

    Example:
        >>> db = injector.resolve(Database)
    """
```

Rules of thumb:

- `packages/`: public top-level APIs always have docstrings; private helpers default to one-line.
- `scripts/` + `tools/`: all top-level functions/classes are documented (private included).
- `examples/`: all top-level functions/classes are documented; module docstring uses the example
  template.
- Signature-level docstring lint (pydoclint) targets `packages/` only; scripts/tools/examples use
  module layout enforcement for presence and private multi-line reasons.
