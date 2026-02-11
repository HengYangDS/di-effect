# 10 Cross-Region and Lifecycle: Retirement and Keys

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

## 10.10 Access Credentials and Key Lifecycle

- Rotate credentials and keys on schedule.
- Revoke keys on role changes or incident response.
- Track key versions in audit logs.
- Automate expiration warnings and renewal workflows.
