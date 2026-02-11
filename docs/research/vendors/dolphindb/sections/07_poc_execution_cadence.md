# 07 Core Templates: POC Cadence

## 7.8 POC Execution Cadence

### 7.8.1 2-4 week cadence

- Week 1: cluster deployment, baseline schemas, sample ingest.
- Week 2: L1 hot path PoC (tick -> minute_base -> patch -> publish).
- Week 3: L2/L3 enrich + PIT reconciliation with replay.
- Week 4: mixed workload tests + HA drills + final report.

### 7.8.2 Exit criteria

- Meet 7.5 thresholds, including L1 latency, patch backlog, and PIT diff.
- Isolation and recovery meet targets.
- Evidence pack assembled per 9.1; checklist aligns with 17.7.
