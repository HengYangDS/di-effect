# 11.6 Result Pipeline Composition

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-RESULT-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.5

```python
from di_effect_core.result.base import Result


def validate_user_id(user_id: int) -> Result[ValueError, int]:
    if user_id <= 0:
        return Result.failure(ValueError("user_id must be positive"))
    return Result.success(user_id)


def load_user(user_id: int) -> Result[Exception, dict]:
    return Result.success({"id": user_id, "name": "Alice"})


result = validate_user_id(42).flat_map(load_user)
```
