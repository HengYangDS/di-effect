# 02 Access and Standards: Ingest Strategy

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
- Latency ranges are examples; align to SLA baselines in 6.7 and vendor SLAs.
