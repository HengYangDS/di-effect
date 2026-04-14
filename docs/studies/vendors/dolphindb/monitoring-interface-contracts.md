---
Status: stable
Date: 2026-04-14
---

# Ops Tooling: Interface Contracts

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-12.04 Interface Contract Examples (REST/JDBC/Stream)

### DDB-12.04.01 REST query (example)

```json
{
  "query": "select * from md_clean_tick_v where sym in ['A','B'] and date >= :start_date and date <= :end_date",
  "timeout_ms": "POLICY_TIMEOUT_MS",
  "limit": "ROW_LIMIT"
}
```

Notes:

- Resolve `POLICY_TIMEOUT_MS` from `policy.tier.TIER.query.timeout_s` and convert to milliseconds.
- Resolve `ROW_LIMIT` from tier contracts or dataset-specific limits.
- REST service constraints and versioning rules: DDB-11.09.02 in
  [services-service-interfaces.md](services-service-interfaces.md).

### DDB-12.04.02 JDBC query profile (example)

```json
{
  "view": "md_clean_tick_v",
  "query": "select * from md_clean_tick_v where sym in ['A','B'] and date >= :start_date and date <= :end_date",
  "timeout_ms": "POLICY_TIMEOUT_MS",
  "max_rows": "ROW_LIMIT"
}
```

Notes:

- Resolve `POLICY_TIMEOUT_MS` from `policy.tier.TIER.query.timeout_s` and convert to milliseconds.
- Resolve `ROW_LIMIT` from tier contracts or dataset-specific limits.
- Enforcement and limits: DDB-11.09.01 in
  [services-service-interfaces.md](services-service-interfaces.md).

### DDB-12.04.03 Stream subscription contract (example)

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
- Subscription semantics and allowed modes: DDB-11.09.03 in
  [services-service-interfaces.md](services-service-interfaces.md).