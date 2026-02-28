# 8.7 Streaming HA and Subscription Failover (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Recover streaming subscriptions without breaking L1 SLAs.

Minimum flow:

1. Detect subscription timeout or disconnect.
2. Resolve new leader and rebuild subscription.
3. Replay from `last_offset` to close gaps.
4. Validate `row_count` and `quality.pass`.

Notes:

- Record failover events in the incident log.
- Replay and validation must not consume L1 hot path pools.
