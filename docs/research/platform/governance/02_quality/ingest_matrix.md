# 02 Access and Standards: Ingest Strategy

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-02.02 Ingest Strategy Matrix

| Source type    | Mode          | Target layer | Idempotent key | Latency and backfill                        |
| -------------- | ------------- | ------------ | -------------- | ------------------------------------------- |
| MySQL sync     | CDC + batch   | Raw to ODS   | pk + op_ts     | `policy.sla.l2.baseline_s`; replay by op_ts |
| FTP files      | batch         | Raw to ODS   | file_hash      | `policy.sla.l3.baseline_s`; replay + dedup  |
| Object storage | batch         | Raw to ODS   | file_hash      | `policy.sla.l3.baseline_s`; replay + dedup  |
| API pull       | pull/backfill | Raw to ODS   | source_id      | `policy.sla.l2.baseline_s`; backfill window |
| MDL intraday   | streaming     | Raw to L1    | tick_id        | `policy.sla.l1.baseline_s`; patch mechanism |

Notes:

- Raw preserves original fields and source identifiers.
- ODS performs normalization and dedup only.
- Latency values use baseline placeholders; align to GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md` baselines and vendor SLAs.
