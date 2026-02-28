# Provider Wiring - Framework

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_SQL_FIRST_EXTRACTION_AND_LOADING.md](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

```python
DATASETS = {
    "orders_snapshot": {"uri": "s3://warehouse/orders_snapshot", "format": "parquet"},
    "orders_raw": {"uri": "/data/orders_raw.csv", "format": "csv"},
}
```

Notes:

- `SqlAlchemyExecutor` implements the `SqlExecutor` protocol for SQLAlchemy engines.
- Swap the executor for MySQL or MSSQL without changing app code.
- Credentials stay in config loaders or secret managers.
- Parameter binding stays outside core for flexibility.
