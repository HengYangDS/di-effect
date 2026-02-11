# 12 Ops Tooling: Interface Contracts

## 12.4 Interface Contract Examples (REST/JDBC/Stream)

### 12.4.1 REST query (example)

```json
{
  "query": "select * from md_clean_tick_v where sym in ['A','B'] and date >= :start_date and date <= :end_date",
  "timeout_ms": "POLICY_TIMEOUT_MS",
  "limit": "ROW_LIMIT"
}
```

Notes:

- Resolve `POLICY_TIMEOUT_MS` from `policy.tier.<tier>.query.timeout_s` and convert to milliseconds.
- Resolve `ROW_LIMIT` from tier contracts or dataset-specific limits.
- See 11.9.2 for REST service constraints and versioning rules.

### 12.4.2 JDBC query profile (example)

```json
{
  "view": "md_clean_tick_v",
  "query": "select * from md_clean_tick_v where sym in ['A','B'] and date >= :start_date and date <= :end_date",
  "timeout_ms": "POLICY_TIMEOUT_MS",
  "max_rows": "ROW_LIMIT"
}
```

Notes:

- Resolve `POLICY_TIMEOUT_MS` from `policy.tier.<tier>.query.timeout_s` and convert to milliseconds.
- Resolve `ROW_LIMIT` from tier contracts or dataset-specific limits.
- See 11.9.1 for enforcement and limits.

### 12.4.3 Stream subscription contract (example)

```json
{
  "topic": "tick",
  "schema_version": "v1",
  "mode": "incremental",
  "filters": {
    "sym": ["A", "B"]
  },
  "delivery": {
    "ack": true,
    "batch_size": "BATCH_SIZE"
  }
}
```

Notes:

- Resolve `BATCH_SIZE` and other placeholders from policy defaults and tier contracts.
- See 11.9.3 for subscription semantics and allowed modes.
