# 06 SLA and Supplier Management: Vendor Strategy

## 6.4 External Vendor SLA and Failover Strategy

Vendor registry (example):

| vendor | datasets | ingest_mode | sla | backup | notes |
| --- | --- | --- | --- | --- | --- |
| vendor_a | tick/snapshot | leased line | P99 <= 2s | vendor_b | dual source |
| vendor_c | fundamentals | FTP | daily | local_cache | batch |
| vendor_d | news | API | <= 30m | local_cache | dedup |

Principles:

- L1 hot path requires dual-source or switchable backups.
- Map vendor SLA to internal runbooks.
- Vendor incidents logged in `vendor_incident_log`.
- SLA values are examples; align to 6.7 baselines and vendor contracts.
