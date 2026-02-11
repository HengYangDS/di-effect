# 14 Scale and SLA: Multi-Market and DR

## 14.5 Multi-Market and Multi-Timezone Rules

- Normalize event_time and ingest_time.
- Store original timezone metadata.
- Serve standardized timezone in outputs.

## 14.6 DR and Active-Active Strategy (Concept)

- Single writer, multiple readers to avoid conflicts.
- Replicate critical tables across primary/secondary or clusters.
- DR drills are part of routine ops.
