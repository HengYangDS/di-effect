# Appendix K: Policy Compliance Checklist

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Provide a minimal production readiness checklist.

Key takeaways:

- Governance, quality, and lineage are mandatory for prod.
- Runtime policies must be explicit.

Checklist:

- Metadata keys pass CI validation.
- `quality.profile` is set for all pipelines; `trigger.*` is set for event-driven pipelines.
- `schema.*` is set for external datasets; `sql.*`/`ddb.*` are set for DB-native steps.
- `checkpoint.*` is set for streaming/long-running runs; `backfill.*` is set for replay.
- `resource.*` + `sla.*` are set for critical workloads.
- `obs.*` is set for tier-1 datasets.
- `source.*` + `sink.*` are set for external IO; `governance.*` is set when PII is processed.

---
