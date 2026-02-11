# 10 Cross-Region and Lifecycle: Retirement

## 10.9 Data Product Retirement and Replacement

Retirement flow:

1. Mark `deprecated=true` with announcement and alternatives.
2. Keep dual-write/compat period during transition.
3. Freeze writes and shut down external access at end of grace period.
4. Archive/delete and update data map and audit events.

Grace period guidance:

| Tier | Grace period | Notes |
| --- | --- | --- |
| Gold | >= 90 days | external notice required |
| Silver | >= 60 days | negotiable |
| Bronze | >= 30 days | minimal impact |
