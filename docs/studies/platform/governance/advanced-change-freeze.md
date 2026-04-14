---
Status: stable
Date: 2026-04-14
---

# Cross-Region and Lifecycle: Change Freeze

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-10.06 Change Freeze Windows

| Window        | Description                    | Allowed changes       |
| ------------- | ------------------------------ | --------------------- |
| pre-market    | defined before open (calendar) | emergency fixes only  |
| trading hours | during session                 | no production changes |
| post-market   | defined after close (calendar) | standard releases     |
| weekends      | non-trading                    | major upgrades        |

Notes:

- Window boundaries follow trading sessions GOV-06.03 in
  [`sla-trading-sessions.md`](sla-trading-sessions.md) and change calendar policy.

Emergency changes:

- Require `incident_id` and rollback window.
- Limited to L1 hot path fixes.