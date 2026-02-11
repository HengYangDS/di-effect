# 10 Ops Productization: Ingest Standardization

## 10.8 Data Ingest and Standardization

### 10.8.1 Unified event fields

- `event_time`: time of the source event.
- `ingest_time`: time of ingestion.
- `source_id`: source identifier.
- `seq`: idempotent sequence.

### 10.8.2 Ingest patterns

- Batch: file/object storage -> `loadTextEx` -> Raw Zone.
- Streaming: stream table -> engines -> Clean/Feature Zones.
- CDC: change stream -> PKEY current state -> OLAP snapshots.
