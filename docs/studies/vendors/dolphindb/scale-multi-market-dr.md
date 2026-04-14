---
Status: stable
Date: 2026-04-14
---

# Scale and SLA: Multi-Market and DR

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


## DDB-14.05 Multi-Market and Multi-Timezone Rules

- Normalize event_time and ingest_time.
- Store original timezone metadata.
- Serve standardized timezone in outputs.
- **Last Updated**: 2026-02-20

---

## DDB-14.06 DR and Active-Active Strategy (Concept)

- Single writer, multiple readers to avoid conflicts.
- Replicate critical tables across primary/secondary or clusters.
- DR drills are part of routine ops.