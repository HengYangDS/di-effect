# Appendix Q: Integration Acceptance Checklist (Minimum)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Provide a single acceptance checklist across platform integrations.

| Capability        | Minimum deliverables                               | Verification signal        |
| ----------------- | -------------------------------------------------- | -------------------------- |
| Lineage           | dataset ids + lineage emit + adapter export        | lineage graph renders      |
| Catalog/data map  | catalog ingest + ownership + schema version        | dataset searchable         |
| BI/semantic layer | curated datasets + `bi.*` metadata + access policy | dashboard connects         |
| Streaming         | checkpoint store + lag metrics + PIT fallback      | replay succeeds            |
| Feature store/ML  | feature registry + PIT training view               | leakage tests pass         |
| Data quality      | checks + thresholds + gating policy                | quality pass/fail signal   |
| API/sharing       | access control + audit events + SLA metadata       | audit log entries          |
| Source resilience | ordered candidates + failover + staleness bound    | audit event + freshness ok |

Notes:

- Keep acceptance evidence in CI artifacts and audit sinks.
- Use the same dataset ids across catalog, lineage, BI, and APIs.
- Source resilience evidence is required only when `source.candidates` is configured.

---
