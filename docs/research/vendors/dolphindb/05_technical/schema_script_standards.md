# 06 Implementation Delivery Readiness: Schema and Script Standards

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-06.05 Schema and Script Standards

### DDB-06.05.01 Schema conventions

- Use dataset and field naming in DDB-10.01.01 and DDB-10.01.02 in `docs/research/vendors/dolphindb/sections/10_ops_metadata_isolation.md` as the canonical standard.
- Keep `ts` + `date` alignment consistent with ingest fields per DDB-10.08.01 in `docs/research/vendors/dolphindb/sections/10_ops_ingest_standardization.md`.
- Preserve raw fields alongside normalized fields for audit and replay.

### DDB-06.05.02 Script and job conventions

- Align job metadata with GOV-05.03 in `docs/research/platform/governance/sections/05_job_governance.md` and metadata registration per DDB-10.01.03 in `docs/research/vendors/dolphindb/sections/10_ops_metadata_isolation.md`.
- Batch jobs run in batch pools; streaming logic must be replayable.
- Job names include data domain and version, matching dataset naming.
