# 07 Core Templates: POC Cadence

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-07.08 POC Execution Cadence

### DDB-07.08.01 2-4 week cadence

- Week 1: cluster deployment, baseline schemas, sample ingest.
- Week 2: L1 hot path PoC (tick to minute_base to patch to publish).
- Week 3: L2/L3 enrich + PIT reconciliation with replay.
- Week 4: mixed workload tests + HA drills + final report.

### DDB-07.08.02 Exit criteria

- Meet DDB-07.05 in `docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md` thresholds, including L1 latency, patch backlog, and PIT diff.
- Isolation and recovery meet targets.
- Evidence pack assembled per DDB-09.01 in `docs/research/vendors/dolphindb/sections/09_evidence_pack.md`; checklist aligns with DDB-17.07 in `docs/research/vendors/dolphindb/sections/17_phase1_execution.md`.
