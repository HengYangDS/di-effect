# 02 Access and Standards: Ingest Strategy

## 2.2 Ingest Strategy Matrix

| Source type | Mode | Target layer | Idempotent key | Typical latency | Backfill strategy |
| --- | --- | --- | --- | --- | --- |
| MySQL sync | CDC + batch | Raw -> ODS | pk + op_ts | `policy.sla.l2.baseline_s` | replay by op_ts |
| FTP files | batch | Raw -> ODS | file_hash | `policy.sla.l3.baseline_s` | replay + dedup |
| Object storage | batch | Raw -> ODS | file_hash | `policy.sla.l3.baseline_s` | replay + dedup |
| API pull | pull/backfill | Raw -> ODS | source_id | `policy.sla.l2.baseline_s` | backfill window |
| MDL intraday | streaming | Raw -> L1 | tick_id | `policy.sla.l1.baseline_s` | patch mechanism |

Notes:

- Raw preserves original fields and source identifiers.
- ODS performs normalization and dedup only.
- Latency values use baseline placeholders; align to 6.7 baselines and vendor SLAs.
