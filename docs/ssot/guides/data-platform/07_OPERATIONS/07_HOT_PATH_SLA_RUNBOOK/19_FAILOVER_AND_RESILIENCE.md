# Failover and Resilience

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Avoid single points of failure on the hot path.

Ingestion:

- Multi-source fallback (primary feed + backup transport).
- Consumer groups with N+1 capacity.

Storage:

- DolphinDB cluster redundancy and write retries.
- Raw hot feed archived to object storage for replay.

Orchestration:

- Dagster handles hot path streaming.
- Airflow handles scheduled backfill and reconciliation.
