# 17 Closeout Phase Plan: Phase 1 Execution

## 17.7 Phase 1 POC Execution Checklist

Goal: validate DolphinDB capability, SLA, and consistency with a minimal closed loop.

Steps:

1. Scope freeze: select 1-2 critical paths (tick -> minute -> serving).
2. Data prep: confirm `schema.version`, partition keys, and sample window.
3. Pipeline build: ingest -> clean -> aggregate -> publish.
4. Performance tests: throughput, P95/P99 baselines.
5. Consistency checks: batch/stream parity, PIT/replay alignment.
6. Reliability drills: subscription interruptions, patch, HA failover.
7. Evidence pack: generate auditable outputs (see 9.1).

Minimum acceptance:

- Use the quantified thresholds in 7.5; document deviations and waivers.
