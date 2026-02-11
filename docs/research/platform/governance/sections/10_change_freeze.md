# 10 Cross-Region and Lifecycle: Change Freeze

## 10.6 Change Freeze Windows

| Window | Description | Allowed changes |
| --- | --- | --- |
| pre-market | defined before open (calendar) | emergency fixes only |
| trading hours | during session | no production changes |
| post-market | defined after close (calendar) | standard releases |
| weekends | non-trading | major upgrades |

Notes:

- Window boundaries follow trading sessions (6.3) and change calendar policy.

Emergency changes:

- Require `incident_id` and rollback window.
- Limited to L1 hot path fixes.
