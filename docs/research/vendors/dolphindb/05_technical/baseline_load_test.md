# 06 Implementation Delivery Readiness: Baseline Load Tests

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-06.06 Baseline Load Test Plan

### DDB-06.06.01 Ingest baseline

- Single-day tick ingestion.
- Multi-day partition imports.

### DDB-06.06.02 Query baseline

- P95 for asof joins.
- P95 for time-window aggregates.

### DDB-06.06.03 Streaming baseline

- End-to-end lag.
- Backlog handling capacity.
