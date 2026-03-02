# Policy Validation - Metadata Lint

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

> **Goal**: Validate metadata keys and types without blocking evolution.

Key takeaways:

- Type/key validation is strict in CI; runtime warns and preserves unknown keys.
- Semantic rules prevent invalid combinations.

## Type/Key Validation and Workflow - SSOT

The policy registry is the schema SSOT for allowed keys and types (pipeline and step); Policy DSL -
Metadata Keys is the documentation mirror. Unknown keys are warnings by default and errors in
strict mode.

```text
load_policy_keys(source): parse policy registry (SSOT) or optional JSON export (derived) -> {profiles, keys}
validate_policy_metadata(meta, schema, strict): unknown key -> error only if strict; type mismatch -> error
validate_with_policy(pipeline_meta, step_meta, strict): load_policy_keys(source); run type checks + semantic checks (Semantic Validation Rules - Summary); return errors
policy_mode(env): strict+fail in ('ci'); warn and preserve in runtime
```

Notes:

- Use strict mode in CI for fast feedback; runtime warns and preserves unknown keys for
  availability.
- `validate_policy_semantics` follows Semantic Validation Rules - Summary.
- Include semantic lint for `trigger.*` and `backfill.*` during registration.
- CI should lint the policy registry (SSOT-11 in
  [Runbook Registry](../../reference/05_RUNBOOK_REGISTRY.md)).
- Verify Policy DSL - Metadata Keys mirror alignment. Optional JSON export generation uses SSOT-12
  in
  [Runbook Registry](../../reference/05_RUNBOOK_REGISTRY.md).

### Semantic Validation Rules - Summary

Summary:

- `trigger.*`: event trigger requires `trigger.source` + `trigger.event`; non-event must not set
  `trigger.event`.
- `backfill.*`: require `backfill.window` or `backfill.event_window`; event window only for event
  triggers.
- `SQL_*`: `RESOURCE_URI` required for SQL steps; `SQL_MODE` requires `RESOURCE_URI`; allow listed
  dialects/modes.
- `DDB_*`: `RESOURCE_URI` + `DDB_TARGET_TABLE` together.
- `source.*`: required fields vary by source type; failover/degrade rules apply when
  `source.candidates` or `source.degrade.*` are set.
- `sink.*`: required fields vary by sink type; `sink.mode` restricted to allowed values.

Notes:

- Run semantic checks in CI or at pipeline registration time.
- Keep semantic lint in adapters to avoid core coupling.
- Validate `source.*` and `sink.*` completeness for connector steps.

### Semantic Validation Rules - Detail

#### `trigger.*`

- `trigger.type` in {schedule,event,manual}.
- `trigger.source` in {dataset,kafka,http,custom}.
- If `trigger.type=event`, require `trigger.event` + `trigger.source`.
- If `trigger.type!=event`, `trigger.event` must be empty.

#### `backfill.*`

- If any of `backfill.max_runs`, `backfill.dedup_key`, `backfill.late_policy` set, require
  `backfill.window` or `backfill.event_window`.
- `backfill.event_window` requires `trigger.type=event`.
- `backfill.dedup_key` requires `backfill.event_window`.
- `backfill.late_policy` in {drop,reprocess,quarantine}.
- `backfill.max_runs` must be positive.

#### `SQL_*`

- `RESOURCE_URI` required for SQL steps.
- `SQL_MODE` requires `RESOURCE_URI`.
- `SQL_DIALECT` in {postgres,mysql,mssql}.
- `SQL_MODE` in {extract,execute}.
- When `RESOURCE_URI` is a `res://` SQL URI, `SQL_DIALECT` should match the URI dialect when set.

#### `DDB_*`

- `RESOURCE_URI` and `DDB_TARGET_TABLE` required together.
- `ddb.table.type`/`ddb.table.partition`/`ddb.table.options` are optional descriptors for table
  intent.

#### `source.*`

- `source.type` in {rdbms,duckdb,file,ftp,s3,oss,api,redis,binlog,kafka,memmap,dolphindb}.
  - `rdbms` requires `RESOURCE_URI` or `source.table`.
  - `file` requires `source.path`.
  - `ftp`/`s3`/`oss` require `source.uri`.
  - `file`/`ftp`/`s3`/`oss` require `source.format`.
  - `kafka` requires `source.params` or `source.uri`.
  - `api` requires `source.url`.
  - `memmap` requires `source.path` + `memmap.dtype` + `memmap.shape`.
  - `dolphindb` requires `RESOURCE_URI` and `DDB_TARGET_TABLE`.
  - `duckdb` requires `source.table` or `RESOURCE_URI` (database via `source.params.database` or
    `source.path`).

**Continued**:

- `source.candidates` must be a list of URIs/paths compatible with `source.type`.
- `source.failover.mode` in {none,auto,manual}.
- `source.degrade.policy` in {stop,last_success}.
- If `source.degrade.policy` is set, require `source.degrade.max_staleness_s`.

#### `sink.*`

- `sink.type` in {file,s3,oss,ftp,duckdb,dolphindb,rdbms,memmap}.
- `file` requires `sink.path` and `sink.format`.
- `s3`/`oss`/`ftp` require `sink.uri` and `sink.format`.
- `duckdb`/`dolphindb`/`rdbms` require `sink.table`.
- `memmap` requires `sink.path` + `memmap.dtype` + `memmap.shape`.
- `sink.mode` in {append,overwrite,merge}.
