# Governance, Lineage, Data Map (Definitions)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Clarify the three platform governance surfaces.

Governance:

- Access control (dataset, row, and field level).
- Classification and redaction policies.
- Audit trails, retention, and compliance checks.

Lineage:

- Dataset and column lineage from source to sink.
- Runtime lineage emitted from each step execution.
- Supports impact analysis and backfill safety.

Data map:

- Catalog of datasets, ownership, SLAs, and quality status.
- Searchable metadata, not only schema.
- Used by analysts, risk, and data services.
