# SQL-to-DolphinDB - ELT Pattern

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_SQL_FIRST_EXTRACTION_AND_LOADING.md](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

```python
from typing import Mapping

from typing_extensions import Protocol


class DolphinDbClient(Protocol):
    def run_script(self, path: str, params: Mapping[str, object]) -> object:
        raise NotImplementedError("DolphinDbClient.run_script must be implemented")
```

Notes:

- `orders_stage` must be in a staging location readable by DolphinDB.
- Use `SQL_MODE="execute"` for DDL or merge operations when needed.
