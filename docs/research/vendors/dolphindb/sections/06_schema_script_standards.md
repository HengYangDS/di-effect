# 06 Implementation Delivery Readiness: Schema and Script Standards

## 6.5 Schema and Script Standards

### Schema conventions

- `ts` is the primary time column with consistent naming.
- `sym` uses standardized symbol encoding.
- Preserve raw fields alongside normalized fields.

### Script and job conventions

- Batch jobs run in batch pools.
- Streaming logic must be replayable.
- Job names include data domain and version.
