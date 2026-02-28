# Extract and Load Skeleton - Code-as-Config

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_SQL_FIRST_EXTRACTION_AND_LOADING.md](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

```python
from typing import Mapping

from typing_extensions import Protocol


class SourceConnector(Protocol):
    def extract(self, meta: Mapping[str, object]) -> object:
        raise NotImplementedError("SourceConnector.extract must be implemented")


class SinkConnector(Protocol):
    def load(self, data: object, meta: Mapping[str, object]) -> object:
        raise NotImplementedError("SinkConnector.load must be implemented")
```

Notes:

- `extract_step` and `load_step` are DSL sugar around `source.*` and `sink.*`.
- Replace `source.type` with `file`, `ftp`, `s3`, or `api` as needed.
- Outputs remain datasets; IO managers handle file formats.
- For SQL-only, remove `transform`.
- For in-db ELT, replace `transform` + `load_step` with `dolphindb_step`.
