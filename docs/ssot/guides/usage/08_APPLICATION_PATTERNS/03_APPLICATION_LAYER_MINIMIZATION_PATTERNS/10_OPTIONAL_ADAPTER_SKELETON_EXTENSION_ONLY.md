# 11.10 Optional Adapter Skeleton - Extension-Only

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-ADAPTER-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.9

```python
from typing import Any
import importlib


def require_optional(module: str) -> Any:
    try:
        return importlib.import_module(module)
    except ImportError as exc:
        raise RuntimeError(f"Optional dependency required: {module}") from exc


def build_dataframe_adapter() -> Any:
    pandas = require_optional("pandas")

    def to_frame(rows: Any) -> Any:
        return pandas.DataFrame(rows)

    return to_frame
```
