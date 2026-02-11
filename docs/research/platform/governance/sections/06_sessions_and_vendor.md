# 06 SLA and Supplier Management: Sessions and Vendor Strategy

## 6.3 Asset Sessions and Trading Hours Strategy

Example sessions:

| Asset | Session type | Example hours | trade_date mapping |
| --- | --- | --- | --- |
| Equity | day | 09:30-11:30, 13:00-15:00 | same day |
| Futures | day | 09:00-11:30, 13:30-15:00 | same day |
| Futures | night | 21:00-02:30 | next day |
| Options | day | 09:30-15:00 | same day |
| FX | 24x5 | Mon-Fri | session slices |

Principles:

- `trade_date` comes from `calendar`, not `event_time`.
- Night sessions need explicit mapping to avoid bar misalignment.
- Half-day and holidays must be in `calendar`.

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
