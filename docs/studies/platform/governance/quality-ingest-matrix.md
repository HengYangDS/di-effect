---
Status: stable
Date: 2026-04-14
---

# Access and Standards: Ingest Strategy

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-02.02 Ingest Strategy Matrix

| Source type    | Mode          | Target layer | Idempotent key | Latency and backfill                            |
| -------------- | ------------- | ------------ | -------------- | ----------------------------------------------- |
| MySQL sync     | CDC + batch   | Raw to ODS   | pk + source_ts | `policy.sla.l2.baseline_s`; replay by source_ts |
| FTP files      | batch         | Raw to ODS   | file_hash      | `policy.sla.l3.baseline_s`; replay + dedup      |
| Object storage | batch         | Raw to ODS   | file_hash      | `policy.sla.l3.baseline_s`; replay + dedup      |
| API pull       | pull/backfill | Raw to ODS   | source_id      | `policy.sla.l2.baseline_s`; backfill window     |
| MDL intraday   | streaming     | Raw to L1    | tick_id        | `policy.sla.l1.baseline_s`; patch mechanism     |

Notes:

- Raw preserves original fields and source identifiers.
- ODS performs normalization and dedup only.
- Latency values use baseline placeholders; align to GOV-06.07 in
  [`sla-sla-baselines.md`](sla-sla-baselines.md) baselines and vendor SLAs.