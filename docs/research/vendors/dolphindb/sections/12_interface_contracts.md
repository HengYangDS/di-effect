# 12 Ops Tooling: Interface Contracts

## 12.4 Interface Contract Examples (REST/JDBC/Stream)

### 12.4.1 REST query (example)

```json
{
  "query": "select * from md_clean_tick_v where sym in ['A','B'] and date>=2025.01.01",
  "timeout_ms": 3000,
  "limit": 100000
}
```

Notes:

- See 11.9.2 for REST service constraints and versioning rules.

### 12.4.2 JDBC query profile (example)

```json
{
  "view": "md_clean_tick_v",
  "query": "select * from md_clean_tick_v where sym in ['A','B'] and date>=2025.01.01",
  "timeout_ms": 3000,
  "max_rows": 100000
}
```

Notes:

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
    "batch_size": 1000
  }
}
```

Notes:

- See 11.9.3 for subscription semantics and allowed modes.
