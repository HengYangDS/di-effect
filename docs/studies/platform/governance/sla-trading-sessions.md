---
Status: stable
Date: 2026-04-14
---

# SLA and Supplier Management: Trading Sessions

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-06.03 Asset Sessions and Trading Hours Strategy

Session templates:

| Asset   | Session type | Session template           | trade_date mapping |
| ------- | ------------ | -------------------------- | ------------------ |
| Equity  | day          | `equity_day` (calendar)    | same day           |
| Futures | day          | `futures_day` (calendar)   | same day           |
| Futures | night        | `futures_night` (calendar) | next day           |
| Options | day          | `options_day` (calendar)   | same day           |
| FX      | continuous   | `fx_week` (calendar)       | session slices     |

Principles:

- `trade_date` comes from `calendar`, not `event_time`.
- Night sessions need explicit mapping to avoid bar misalignment.
- Half-day and holidays must be in `calendar`.
- Session hours live in `calendar`; do not hardcode in downstream logic.