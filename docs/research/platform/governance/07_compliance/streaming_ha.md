# 07 Quality and Reliability: Streaming HA

- **Last Updated**: 2026-02-20

## GOV-07.04 Streaming HA and Subscription Failover

Mechanisms:

- Stream table HA with Raft.
- Subscribers track `last_offset` and `actionName`.
- Failover re-subscribes and replays from offset.

Switch flow:

1. Detect timeout or disconnect.
2. Discover new leader and rebuild subscription.
3. Replay from `last_offset`.
4. Validate `row_count` and `quality_pass`.

Notes:

- Record recovery in `incident_log`.
- Failover must not consume L1 hot pools.
