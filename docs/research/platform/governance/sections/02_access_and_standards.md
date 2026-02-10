# 02 Access and Standards

## 2.1 Field-Level Access and Masking Template

| role | allow_fields | mask_fields | notes |
| --- | --- | --- | --- |
| role:research | * | - | internal research full access |
| role:trading | ts,sym,price,volume | - | trading read-only |
| role:external | ts,sym,close | close:round_2 | external access |

Policy example (JSON):

```json
{
  "dataset_id": "ds://market/minute_rt",
  "rules": [
    {"role": "role:research", "allow": ["*"], "mask": []},
    {"role": "role:external", "allow": ["ts", "sym", "close"], "mask": ["close:round_2"]}
  ]
}
```

Notes:

- Masking should be enforced at view or API layers.
- Audit must record user, time, fields, and policy version.

## 2.2 Ingest Strategy Matrix

| Source type | Mode | Target layer | Idempotent key | Typical latency | Backfill strategy |
| --- | --- | --- | --- | --- | --- |
| MySQL sync | CDC + batch | Raw -> ODS | pk + op_ts | 1-10s | replay by op_ts |
| FTP files | batch | Raw -> ODS | file_hash | 5-60m | replay + dedup |
| Object storage | batch | Raw -> ODS | file_hash | 5-60m | replay + dedup |
| API pull | pull/backfill | Raw -> ODS | source_id | 1-30m | backfill window |
| MDL intraday | streaming | Raw -> L1 | tick_id | 50ms-2s | patch mechanism |

Notes:

- Raw preserves original fields and source identifiers.
- ODS performs normalization and dedup only.

## 2.3 Quality Gate Thresholds (By Data Type)

| Type | Key check | Suggested threshold | Failure action |
| --- | --- | --- | --- |
| tick/snapshot | dedup ratio | <= 0.5% | block publish |
| tick/snapshot | out-of-order | <= 0.1% | trigger replay |
| minute | gap ratio | <= 0.2% | patch backfill |
| daily | row drift | <= 2% | quarantine |
| fundamentals | critical nulls | <= 0.5% | block publish |
| news | dedup ratio | <= 2% | degrade to alert |

Notes:

- Thresholds should be refined by asset class and venue.
- Gold datasets block on violations; Silver/Bronze can degrade.

## 2.4 Research vs Production Consistency Check

Steps:

1. Freeze `schema.name/version` and `as_of_time`.
2. Run key DAGs in research and production.
3. Compare `row_count`, `checksum`, and quantiles.
4. Sample diff details and record root cause.

Suggested gates:

- Row diff <= 0.1%.
- Checksum diff = 0.
- Key quantile diff <= 0.5%.

## 2.5 Asset Naming and Versioning Standards

- `dataset_id`: `ds://{domain}/{name}`, avoid env prefixes.
- `schema.name`: `{name}_v{major}` (e.g., `minute_rt_v1`).
- `schema.version`: `major.minor.patch`; bump major on incompatible changes.
- `partition`: standardize on `date+sym` or `trade_date+sym`.
- `tier`: only `gold/silver/bronze`.

Notes:

- Naming and versioning are the first governance gate.
- Production forbids `tmp/test/dev` naming.

## 2.6 Lineage and Governance Event Format

Event types:

- `ingest`, `transform`, `publish`, `backfill`, `schema_change`.
- `quality_gate`, `access_grant`, `access_revoke`.

Event template (JSON):

```json
{
  "event_id": "evt_20260210_001",
  "event_type": "transform",
  "ts": "2026-02-10T12:00:00Z",
  "dataset_id": "ds://market/minute_rt",
  "schema": {"name": "minute_rt_v1", "version": "1.0.0"},
  "producer": "dagster:minute_pipeline",
  "inputs": ["ds://market/tick_rt"],
  "outputs": ["ds://market/minute_rt"],
  "metrics": {"row_count": 1200000, "checksum": "md5:xxxx"},
  "result": "success"
}
```

Notes:

- Events sync to data map lineage and audit logs.
- `schema_change` must include reason and rollback window.
