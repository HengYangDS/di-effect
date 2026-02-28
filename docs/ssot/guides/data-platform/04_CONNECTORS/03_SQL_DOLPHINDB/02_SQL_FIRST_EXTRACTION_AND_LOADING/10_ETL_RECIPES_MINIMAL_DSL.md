# ETL Recipes - Minimal DSL

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_SQL_FIRST_EXTRACTION_AND_LOADING.md](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

| Recipe                | Source                           | Sink                      | Required Keys                                                  |
| --------------------- | -------------------------------- | ------------------------- | -------------------------------------------------------------- |
| RDBMS -> File         | `source.type=rdbms`              | `sink.type=file`          | `RESOURCE_URI`, `SQL_DIALECT`, `sink.path`, `sink.format`      |
| RDBMS -> DuckDB       | `source.type=rdbms`              | `sink.type=duckdb`        | `RESOURCE_URI`, `SQL_DIALECT`, `sink.table`                    |
| File/FTP/S3 -> DuckDB | `source.type` in {file, ftp, s3} | `sink.type=duckdb`        | `source.path` or `source.uri`, `source.format`, `sink.table`   |
| API -> S3/File        | `source.type=api`                | `sink.type` in {s3, file} | `source.url`, `sink.uri` or `sink.path`, `sink.format`         |
| S3/File -> DolphinDB  | `source.type` in {s3, file}      | `sink.type=dolphindb`     | `source.uri` or `source.path`, `source.format`, `sink.table`   |
| DolphinDB -> File     | `source.type=dolphindb`          | `sink.type=file`          | `RESOURCE_URI`, `DDB_TARGET_TABLE`, `sink.path`, `sink.format` |

Notes:

- Formats include csv/parquet/feather.
- `source.params` applies to API queries.
- `sink.database` and `sink.mode` are optional for DuckDB/DolphinDB.
- IO managers can map JSON to parquet.
