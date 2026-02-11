# 10 Cross-Region and Lifecycle: Change Freeze

## 10.6 Change Freeze Windows

| Window | Description | Allowed changes |
| --- | --- | --- |
| pre-market | 30m before open | emergency fixes only |
| trading hours | during session | no production changes |
| post-market | 30m after close | standard releases |
| weekends | non-trading | major upgrades |

Emergency changes:

- Require `incident_id` and rollback window.
- Limited to L1 hot path fixes.
