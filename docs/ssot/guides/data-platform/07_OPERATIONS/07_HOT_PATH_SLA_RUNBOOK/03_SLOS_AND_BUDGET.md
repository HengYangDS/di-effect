# SLOs and Budget

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Fix the SLA and enforce a strict latency budget.

SLO targets:

| Dataset             | SLA target               | Notes                 |
| ------------------- | ------------------------ | --------------------- |
| tick/quote/snapshot | \<= 5s end-to-end        | event_time -> publish |
| minute_base v0      | \<= 5s after minute end  | strict publish window |
| minute_patch        | \<= 60s after late event | patch is append-only  |
| L2 intraday enrich  | \<= 5 min                | may patch L1 outputs  |
| L3 finalize         | T+0/T+1                  | PIT correctness gate  |

Budget allocation (P99, example):

- ingest/backhaul \<= 1.5s
- normalize + dedupe \<= 0.7s
- aggregate + write \<= 2.0s
- publish \<= 0.8s

Notes:

- If any stage exceeds budget for 3 consecutive windows, trigger degradation.
- L3 finalization can lag without violating L1 SLA.
- Track stage timing where available so budgets are observable, not inferred.
