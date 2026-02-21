# 06 SLA and Supplier Management: Vendor Strategy

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-06.04 External Vendor SLA and Failover Strategy

Vendor registry (example):

| vendor   | datasets      | ingest_mode | sla                              | backup/notes          |
| -------- | ------------- | ----------- | -------------------------------- | --------------------- |
| vendor_a | tick/snapshot | leased line | `policy.sla.l1.baseline_s` (P99) | vendor_b; dual source |
| vendor_c | fundamentals  | FTP         | `policy.sla.l3.baseline_s`       | local_cache; batch    |
| vendor_d | news          | API         | `policy.sla.l2.baseline_s`       | local_cache; dedup    |

Principles:

- L1 hot path requires dual-source or switchable backups.
- Map vendor SLA to internal runbooks.
- Vendor incidents logged in `vendor_incident_log`.
- SLA values use baseline placeholders; align to GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md` baselines and vendor contracts.
