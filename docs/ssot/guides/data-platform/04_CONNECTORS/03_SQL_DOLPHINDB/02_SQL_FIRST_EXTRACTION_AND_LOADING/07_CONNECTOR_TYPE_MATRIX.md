# Connector Type Matrix

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_SQL_FIRST_EXTRACTION_AND_LOADING.md](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

| Type        | Role   | Required Keys                      | Optional Keys                | Notes               |
| ----------- | ------ | ---------------------------------- | ---------------------------- | ------------------- |
| `rdbms`     | source | `RESOURCE_URI` or `source.table`   | `SQL_PARAMS`                 | Uses `SQL_DIALECT`  |
| `duckdb`    | source | `RESOURCE_URI` or `source.table`   | `source.params`              | DuckDB local DB     |
| `file`      | source | `source.path`                      | `source.format`              | csv/parquet/feather |
| `ftp`       | source | `source.uri`                       | `source.format`              | ftp(s)              |
| `s3`        | source | `source.uri`                       | `source.format`              | s3, s3a, or oss     |
| `api`       | source | `source.url`                       | `source.params`              | GET or POST         |
| `dolphindb` | source | `RESOURCE_URI`, `DDB_TARGET_TABLE` | `DDB_DATABASE`, `DDB_PARAMS` | script-driven       |
| `file`      | sink   | `sink.path`, `sink.format`         | -                            | csv/parquet/feather |
| `s3`        | sink   | `sink.uri`, `sink.format`          | -                            | object storage      |
| `duckdb`    | sink   | `sink.table`                       | `sink.database`, `sink.mode` | append/overwrite    |
| `dolphindb` | sink   | `sink.table`                       | `sink.database`, `sink.mode` | table load          |

Notes:

- Use `sink.mode` for append, overwrite, or merge behavior.
- For RDBMS, prefer `RESOURCE_URI` (res://) to keep SQL in files.
- For any source type, `source.candidates` and `source.degrade.*` enable failover and bounded
  degradation.
- When `RESOURCE_URI` points to a DolphinDB script, `DDB_TARGET_TABLE` is required (source or sink).
