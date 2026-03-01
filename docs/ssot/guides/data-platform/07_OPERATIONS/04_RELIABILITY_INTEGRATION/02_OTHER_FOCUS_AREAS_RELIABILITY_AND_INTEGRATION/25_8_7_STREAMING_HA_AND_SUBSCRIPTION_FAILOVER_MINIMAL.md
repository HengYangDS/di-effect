# Streaming HA and Subscription Failover (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Recover streaming subscriptions without breaking L1 SLAs.

Minimum flow:

1. Detect subscription timeout or disconnect.
1. Resolve new leader and rebuild subscription.
1. Replay from `last_offset` to close gaps.
1. Validate `row_count` and `quality.pass`.

Notes:

- Record failover events in the incident log.
- Replay and validation must not consume L1 hot path pools.
