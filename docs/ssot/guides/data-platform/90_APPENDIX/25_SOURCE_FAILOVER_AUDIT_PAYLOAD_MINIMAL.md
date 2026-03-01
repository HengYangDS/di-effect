# Source Failover Audit Payload (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

> **Goal**: Provide a consistent audit payload for source failover and degradation.

Minimal payload:

```json
{
  "event": "source.failover",
  "run_id": "run_20260127_01",
  "dataset": "ds://raw/orders",
  "primary": "rdbms://orders",
  "fallback": "s3://raw/orders_backup",
  "mode": "auto",
  "degraded": false,
  "staleness_s": 0,
  "ownership.team": "data-platform",
  "timestamp": "2026-01-27T00:00:00Z"
}
```

Degraded payload example:

```json
{
  "event": "source.degraded",
  "run_id": "run_20260127_02",
  "dataset": "ds://raw/orders",
  "primary": "rdbms://orders",
  "fallback": null,
  "mode": "auto",
  "degraded": true,
  "staleness_s": 7200,
  "degrade.max_staleness_s": 86400,
  "ownership.team": "data-platform",
  "timestamp": "2026-01-27T01:00:00Z"
}
```

Notes:

- Always include `run_id`, dataset id, and chosen source (or `null` when degraded).
- Emit `source.failover.count` and `source.degraded` signals alongside the audit event.
- Store payloads in append-only audit sinks.
- Source resilience overview: see
  [Data Platform - Source Resilience
  Cheatsheet](../04_CONNECTORS/04_SOURCE_RESILIENCE_CHEATSHEET.md).
