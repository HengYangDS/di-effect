# 12 Ops Tooling: Interface Contracts

## 12.4 Interface Contract Examples (REST/JDBC/Stream)

### REST query (example)

```json
{
  "query": "select * from md_clean_tick_v where sym in ['A','B'] and date>=2025.01.01",
  "timeout_ms": 3000,
  "limit": 100000
}
```

### JDBC query constraints

- Read-only accounts and views.
- Forced timeouts and row limits.

### Stream subscription contract

- Topics: `tick`, `bar`, `factor`.
- Schema: `ts`, `sym`, `payload`.
- Incremental push only; no full scans.
