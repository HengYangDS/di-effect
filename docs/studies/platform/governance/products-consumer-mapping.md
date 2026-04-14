---
Status: stable
Date: 2026-04-14
---

# Data Products and Examples: Consumer Mapping

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

## GOV-01.04 Consumer Scenario Mapping

| Consumer          | Tier        | Access           | Latency target                                                                   | Notes                     |
| ----------------- | ----------- | ---------------- | -------------------------------------------------------------------------------- | ------------------------- |
| Research/analysis | Silver      | batch/API        | L2/L3 baseline (per GOV-06.07 in [sla-sla-baselines.md](./sla-sla-baselines.md)) | supports as-of and replay |
| Strategy research | Gold/Silver | API/subscription | L1/L2 baseline (per GOV-06.07 in [sla-sla-baselines.md](./sla-sla-baselines.md)) | tiered supply             |
| Live trading      | Gold        | subscription/API | L1 baseline (per GOV-06.07 in [sla-sla-baselines.md](./sla-sla-baselines.md))    | read-only view            |
| Risk              | Gold        | API              | L1 baseline (per GOV-06.07 in [sla-sla-baselines.md](./sla-sla-baselines.md))    | shared with trading       |
| Reporting         | Silver      | batch            | L3 baseline (per GOV-06.07 in [sla-sla-baselines.md](./sla-sla-baselines.md))    | consistent semantics      |
| Data services     | Gold/Silver | API              | L1/L2 baseline (per GOV-06.07 in [sla-sla-baselines.md](./sla-sla-baselines.md)) | SLA-controlled            |

Notes:

- Multi-tier consumption requires explicit tier and SLA.
- Reporting defaults to the L3 baseline window to avoid contention with L1.