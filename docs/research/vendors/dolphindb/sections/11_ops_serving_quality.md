# 11 Ops Serving and Quality

## 11.1 Serving and Materialized Views

- High-frequency queries read serving tables or materialized views.
- Design serving schemas around query patterns and partitions.
- Refresh periodically or incrementally to meet SLA.

## 11.2 Automated Testing and Gates

- L1/L2/L3 validation required before production.
- Store automated load test scripts and SLA reports.
- Enforce quality gates before publish.

### Release regression and metric comparison

- Compare critical query and stream latency before release.
- Run regression within 24h after release.
- Record deltas in change logs.

## 11.3 People and Capability

- Platform team: cluster ops and performance.
- Data team: modeling and quality governance.
- Quant team: factor logic and strategy consumption.
- Security team: access and audit.

## 11.4 Continuous Improvement Loop

- Monthly review of SLA, cost, and quality.
- Partition and index optimization roadmap.
- Evaluate new features (CEP, VectorDB, TextDB).

## 11.5 Data Product Contracts (API/Service)

### Dataset contract fields

- `name`, `owner`, `schema_version`, `refresh_sla`, `quality_level`.

### Service contract example

```json
{
  "dataset": "md_clean_tick",
  "owner": "data-platform",
  "schema_version": "v1",
  "refresh_sla": "5s",
  "quality_level": "gold",
  "access": {
    "protocols": ["jdbc", "rest", "stream_sub"],
    "default_view": "md_clean_tick_v"
  }
}
```

### Data service/API contract (compact)

```json
{
  "name": "market_minute_rt",
  "dataset_id": "ds://market/minute_rt",
  "schema_name": "minute_rt_v1",
  "owner": "data-platform",
  "tier": "gold",
  "sla_max_duration_s": 2,
  "freshness_sla_s": 5,
  "rate_limit_qps": 200,
  "fields": ["ts", "sym", "open", "high", "low", "close", "vwap", "volume"],
  "access": {
    "roles": ["role:trading", "role:risk"],
    "mask": []
  }
}
```

Notes:

- Align API contracts with `catalog.*` and `schema.*`.
- Use the L1 baseline in 7.5 when setting `refresh_sla` for gold tiers.
- Changes follow gates and rollback (see 10.3).

### Versioning and deprecation

- Version API and dataset together; retain old version during transition.
- Major changes provide rollback windows and field alternatives.
- Sync version changes to data map and audit logs.

## 11.6 Data Dictionary and Quality Rules

### Field dictionary template

| Field | Type | Description | Rule |
| --- | --- | --- | --- |
| ts | TIMESTAMP | event time | not null |
| sym | SYMBOL | instrument | must exist in instrument |
| price | DOUBLE | price | >= 0 |
| size | INT | quantity | > 0 |

### Quality rule examples

- ts is non-null and monotonic.
- sym exists in instrument.
- price >= 0.
- size > 0.

## 11.7 Views and Materialization

- Use views as the external interface.
- Materialize high-concurrency queries.
- Refresh based on SLA or incremental updates.

## 11.8 Event Sourcing and Audit

- Record write events and change logs.
- Audit changes to critical views.
- Retain operator and script versions.

## 11.9 R&D and Production Isolation

- Separate research compute pools.
- Production resources with throttling and quotas.
- Isolate test/dev data from production.

## 11.10 Service Interface Design

### JDBC query service

- Read-only accounts and views.
- Enforced query timeouts and concurrency caps.

### REST/HTTP query service

- Standard query endpoints with versioned paths.
- Returns standardized JSON/CSV.

### Streaming subscription service

- Topic-based subscriptions (tick/bar/factor).
- Incremental pushes; avoid full scans.
