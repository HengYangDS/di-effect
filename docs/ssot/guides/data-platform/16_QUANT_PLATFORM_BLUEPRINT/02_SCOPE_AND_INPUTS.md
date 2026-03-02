# Scope and Inputs

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Capture the centralized (non-colo) quant data platform assumptions and constraints.

Inputs (confirmed):

- Data domains: tick, snapshot, minute, daily, fundamentals, analyst, supply chain, industry, news,
  virtual positions.
- Data scale: ~200 datasets today, growing to ~1000.
- Upstream sources: MySQL sync, FTP, object storage, API, files, intraday transfer, colo backhaul.
- Core storage: DolphinDB as the unified warehouse with PIT; object storage and file storage for
  cold.
- Orchestration: Airflow 3 and Dagster; runtime on K8s and VM pools.
- SLA: tick/snapshot/minute \<= 5 seconds end-to-end; batch latency less strict.
- Availability: high availability; PIT correctness mandatory.
- Governance: field-level access control, lineage, data map.
- Consumers: data analysis, data mining, strategy research, live trading, risk, reporting, data
  service API.
- Budget: data 20M RMB, people 20M RMB, other 10M RMB; hybrid cloud.

This blueprint focuses on the centralized layer. L0 colo ultra-low latency is outside the scope and
feeds the centralized hot path.
