# 3. Architecture Concepts

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_GLOSSARY.md](../03_GLOSSARY.md)

### 3.1 Dependency Graph

| Standard term (EN) | Gloss (EN)        | Forbidden terms  | Notes                       |
| ------------------ | ----------------- | ---------------- | --------------------------- |
| DependencyGraph    | dependency graph  | -                | Class name                  |
| topological_sort   | topological sort  | topo_sort        | Method name (full spelling) |
| detect_cycles      | cycle detection   | find_cycles      | Method name                 |
| recursion_stack    | recursion stack   | rec_stack, stack | Variable name               |
| cycle_start_index  | cycle start index | idx, start       | Variable name               |
| visited            | visited set       | -                | Variable name               |

**Example**:

```python
# Correct
from typing import Any

node = "A"


def detect_cycles_correct(self) -> Any:
    recursion_stack = []  # full name
    cycle_start_index = recursion_stack.index(node)
    return cycle_start_index


# Incorrect (avoid abbreviations)
def detect_cycles_incorrect(self) -> Any:
    rec_stack = []  # do not abbreviate
    idx = rec_stack.index(node)  # do not abbreviate
    return idx
```

**Naming rationale**:

- Full descriptive names improve readability and reduce cognitive load

### 3.2 Registry

| Standard term (EN) | Gloss (EN)     | Forbidden terms | Notes         |
| ------------------ | -------------- | --------------- | ------------- |
| Registry           | registry       | Container       | Class name    |
| register           | register       | add, put        | Method name   |
| resolve            | resolve        | get, lookup     | Method name   |
| override           | override       | replace         | Method name   |
| global_version     | global version | version, ver    | Property name |

**Example**:

```python
from di_effect_core.registry.registry import Registry


class UserService:
    pass


registry = Registry()

# Correct
factory = lambda: UserService()
mock = lambda: UserService()
registry.register(UserService, factory)
registry.resolve(UserService)
registry.override(UserService, mock)

# Incorrect
registry.add(UserService, factory)  # unclear semantics
registry.get(UserService)  # confused with dict
```

---
