# 01 Data Products and Examples: Consumer Mapping

## 1.4 Consumer Scenario Mapping

| Consumer | Tier | Access | Latency target | Notes |
| --- | --- | --- | --- | --- |
| Research/analysis | Silver | batch/API | L2/L3 baseline (see 6.7) | supports as-of and replay |
| Strategy research | Gold/Silver | API/subscription | L1/L2 baseline (see 6.7) | tiered supply |
| Live trading | Gold | subscription/API | L1 baseline (see 6.7) | read-only view |
| Risk | Gold | API | L1 baseline (see 6.7) | shared with trading |
| Reporting | Silver | batch | L3 baseline (see 6.7) | consistent semantics |
| Data services | Gold/Silver | API | L1/L2 baseline (see 6.7) | SLA-controlled |

Notes:

- Multi-tier consumption requires explicit tier and SLA.
- Reporting defaults to the L3 baseline window to avoid contention with L1.
