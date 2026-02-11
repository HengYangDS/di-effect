# 06 Implementation Delivery Readiness: Schema and Script Standards

## 6.5 Schema and Script Standards

### 6.5.1 Schema conventions

- Use dataset and field naming in 10.1.1 and 10.1.2 as the canonical standard.
- Keep `ts` + `date` alignment consistent with ingest fields in 10.8.1.
- Preserve raw fields alongside normalized fields for audit and replay.

### 6.5.2 Script and job conventions

- Align job metadata with governance 05_job_governance and metadata registration in 10.1.3.
- Batch jobs run in batch pools; streaming logic must be replayable.
- Job names include data domain and version, matching dataset naming.
