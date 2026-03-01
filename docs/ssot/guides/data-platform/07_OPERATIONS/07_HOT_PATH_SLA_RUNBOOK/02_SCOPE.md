# Scope

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Define the centralized hot path SLA runbook for quant workloads.

Applies to:

- L1 centralized hot path (tick/quote/snapshot + minute bars).
- Central backhaul from colo feeds (L0 is out of scope).
- Multi-tenant production workloads (research, trading, risk, reporting).

Does not cover:

- L0 colo ultra-low latency systems.
- L3 batch-only datasets (covered in PIT/CDC operations docs).
