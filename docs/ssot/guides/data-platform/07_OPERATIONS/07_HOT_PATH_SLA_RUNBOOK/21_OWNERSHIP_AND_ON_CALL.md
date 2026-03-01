# Ownership and On-Call

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Make responsibilities explicit.

Ownership:

- Platform: hot path runtime, policy enforcement, SLA dashboards.
- Data engineering: ingestion pipelines, DolphinDB schemas, backfill.
- Infra/ops: cluster health, network, storage, on-call.
- Research/analysis: data product validation and quality acceptance.

On-call:

- Shared rotation during trading hours.
- P1 pages: ops + platform; P2: data engineering; P3: owner.
