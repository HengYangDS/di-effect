# 10 Ops Productization: Ingest Standardization

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-10.08 Data Ingest and Standardization

### DDB-10.08.01 Unified event fields

- `event_time`: time of the source event.
- `ingest_time`: time of ingestion.
- `source_id`: source identifier.
- `seq`: idempotent sequence.

### DDB-10.08.02 Ingest patterns

- Batch: file/object storage to `loadTextEx` to Raw Zone.
- Streaming: stream table to engines to Clean/Feature Zones.
- CDC: change stream to PKEY current state to OLAP snapshots.
