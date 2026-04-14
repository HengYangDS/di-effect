---
Status: stable
Date: 2026-04-14
---

# Quality and Reliability: Streaming HA

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-07.04 Streaming HA and Subscription Failover

Mechanisms:

- Stream table HA with Raft.
- Subscribers track `last_offset` and `actionName`.
- Failover re-subscribes and replays from offset.

Switch flow:

1. Detect timeout or disconnect.
1. Discover new leader and rebuild subscription.
1. Replay from `last_offset`.
1. Validate `row_count` and `quality_pass`.

Notes:

- Record recovery in `incident_log`.
- Failover must not consume L1 hot pools.