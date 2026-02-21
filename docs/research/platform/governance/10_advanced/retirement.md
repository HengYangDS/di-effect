# 10 Cross-Region and Lifecycle: Retirement

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-10.09 Data Product Retirement and Replacement

Retirement flow:

1. Mark `deprecated=true` with announcement and alternatives.
1. Keep dual-write/compat period during transition.
1. Freeze writes and shut down external access at end of grace period.
1. Archive/delete and update data map and audit events.

Grace period guidance:

- Use the default notice windows per GOV-10.10 in `docs/research/platform/governance/sections/10_retirement_notice_windows.md`.
- Override by contract or regulatory obligations; record updates in the data map and change announcements.
