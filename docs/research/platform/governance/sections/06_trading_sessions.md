# 06 SLA and Supplier Management: Trading Sessions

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
