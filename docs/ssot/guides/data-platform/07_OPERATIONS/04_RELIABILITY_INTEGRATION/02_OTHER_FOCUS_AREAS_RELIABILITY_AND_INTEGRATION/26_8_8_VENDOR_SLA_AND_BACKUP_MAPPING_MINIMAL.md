# 8.8 Vendor SLA and Backup Mapping (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Make external vendor SLAs explicit and auditable.

| Vendor   | Datasets      | Ingest mode  | SLA        | Backup      | Notes       |
| -------- | ------------- | ------------ | ---------- | ----------- | ----------- |
| vendor_a | tick/snapshot | private feed | P99 \<= 2s | vendor_b    | dual-source |
| vendor_c | fundamentals  | FTP          | T+1        | local cache | batch       |
| vendor_d | news          | API          | \<= 30m    | local cache | dedupe      |

Notes:

- L1 hot path must have dual sources or a switchable backup.
- Vendor incidents are recorded in `vendor_incident_log`.
