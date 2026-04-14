---
Status: stable
Date: 2026-04-14
---

# Metadata and Runbooks: Risk Monitoring

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-03.07 Real-Time Risk and Limit Monitoring

Goal: use streaming engines for risk alerts.

- `positions` stored in PKEY/state tables.
- Join market streams with `positions` via `aj`/stream joins.
- Emit metrics to `risk_rt` and alerts to `risk_alert`.

Minimum metrics:

- `exposure_abs`, `exposure_net`, `var_1d`, `limit_breach_flag`.