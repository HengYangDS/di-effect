# Quant Scenario Fit (Pros and Cons)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Evaluate fit for the stated quant platform constraints.

Pros:

- PIT correctness aligns with backtest and audit requirements.
- Hot path patching matches strict latency with later correction.
- DolphinDB in-db compute fits factor and time-series workloads.
- Orchestrator neutrality aligns with Airflow + Dagster mixed usage.

Cons and mitigations:

| Risk                       | Impact                                | Mitigation                                    |
| -------------------------- | ------------------------------------- | --------------------------------------------- |
| 5s SLA on centralized path | burst delays on backhaul or compute   | strict budget + degrade policy + patch tables |
| Governance overhead        | slower delivery if enforced too early | phase in strict policies, use profiles        |
| Multi-tenant in shared DB  | row/column policy complexity          | tenant_id + dataset_id + view-level filters   |
| Dataset growth to 1000     | metadata and lineage scale pressure   | automated catalog sync, owner enforcement     |
