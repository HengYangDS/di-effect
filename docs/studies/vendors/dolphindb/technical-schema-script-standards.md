---
Status: stable
Date: 2026-04-14
---

# Implementation Delivery Readiness: Schema and Script Standards

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-06.05 Schema and Script Standards

### DDB-06.05.01 Schema conventions

- Use dataset and field naming in DDB-10.01.01 and DDB-10.01.02 in
  [operations-metadata-isolation.md](operations-metadata-isolation.md) as the canonical standard.
- Keep `ts` + `date` alignment consistent with ingest fields per DDB-10.08.01 in
  [operations-ingest-standardization.md](operations-ingest-standardization.md).
- Preserve raw fields alongside normalized fields for audit and replay.

### DDB-06.05.02 Script and job conventions

- Align job metadata with GOV-05.03 in [`../../platform/governance/access-job-governance.md`][ref-1]
  and metadata registration per DDB-10.01.03 in
  [operations-metadata-isolation.md](operations-metadata-isolation.md).
- Batch jobs run in batch pools; streaming logic must be replayable.
- Job names include data domain and version, matching dataset naming.

[ref-1]: ../../platform/governance/access-job-governance.md
