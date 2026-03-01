# Core Value and Design Highlights

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Summarize why this architecture is valuable.

Core value:

- Deterministic Spec -> Plan -> Run ensures reproducible data production.
- Policy-first metadata turns governance, quality, and SLOs into contracts.
- Adapter parity allows Airflow, Dagster, and local runs to behave the same.
- PIT and CDC provide auditability and safe backfill under overwrite sources.
- The same runtime can serve batch, streaming, and hybrid without semantic drift.

Design highlights:

- Strict separation between kernel and adapters.
- Late data is handled by patches, not by mutating hot data.
- Multi-scenario reuse (data platform as reference scenario).
- Structured event envelopes enable lineage and audit without ad hoc logging.
