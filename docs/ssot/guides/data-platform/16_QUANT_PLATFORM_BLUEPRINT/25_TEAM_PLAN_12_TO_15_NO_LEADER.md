# Team Plan (12 to 15, No Leader)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Provide a phased organization plan that scales to 15.

Observation:

- The earlier 3 + 3 + 4 + 1 + 2 layout totals 13, not 12.
- For 12, governance should be part-time in analysis until demand grows.

Phase 1 (12 people):

| Group                        | FTE | Focus                                      |
| ---------------------------- | --- | ------------------------------------------ |
| Platform                     | 3   | DSL, orchestration adapters, data services |
| Data engineering             | 3   | ingestion, CDC/PIT, DolphinDB modeling     |
| Research (analysis + mining) | 4   | analysis, mining, quality rules, ownership |
| Infra and ops                | 2   | K8s/VM, storage, monitoring, on-call       |

Phase 2 (15 people, separate analysis and mining):

| Group                 | FTE | Focus                                             |
| --------------------- | --- | ------------------------------------------------- |
| Platform + governance | 3   | platform runtime, metadata, governance automation |
| Data engineering      | 3   | ingestion, CDC/PIT, batch pipelines               |
| Analytics             | 3   | data products, BI, data quality ownership         |
| Mining                | 3   | feature research, intraday signals, model data    |
| Infra and ops         | 3   | SRE, storage, cost control, on-call               |

Ops responsibility:

- Infra and ops owns runtime reliability and incident response.
- Platform and data engineering own data incidents and backfills.
- A shared on-call rotation is required for trading hours.
