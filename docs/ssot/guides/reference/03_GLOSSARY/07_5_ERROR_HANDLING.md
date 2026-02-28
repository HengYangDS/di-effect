# 5. Error Handling

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_GLOSSARY.md](../03_GLOSSARY.md)

### 5.1 Exception Types

| Standard term (EN)      | Gloss (EN)                 | Forbidden terms                                | Notes           |
| ----------------------- | -------------------------- | ---------------------------------------------- | --------------- |
| DependencyNotFoundError | dependency not found error | MissingDependencyError                         | Exception class |
| DependencyCycleError    | circular dependency error  | CircularDependencyError, CyclicDependencyError | Exception class |
| CompilationError        | compilation error          | BuildError                                     | Exception class |
| InjectionError          | injection error            | -                                              | Exception class |

**Example**:

```python
# Exceptions
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.exceptions.cycle import DependencyCycleError


class MissingDependencyError(Exception):
    pass


# Correct
dep_type = "Database"
cycle = ["UserService", "Database"]
raise DependencyNotFoundError(f"Cannot find {dep_type}")
raise DependencyCycleError(f"Cycle: {cycle}")

# Incorrect
raise MissingDependencyError("Database")  # less precise semantics
```

---
