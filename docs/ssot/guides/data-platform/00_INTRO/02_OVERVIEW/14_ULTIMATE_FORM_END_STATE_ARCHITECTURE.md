# Ultimate Form - End-State Architecture

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [Data Platform Overview](../02_OVERVIEW.md)

> **Goal**: Describe the target architecture in a single, unified statement.

End-state intent:

- A **policy-first data fabric** where all scenarios are expressed as specs.
- A **single execution kernel** (DI-Effect core) with many adapters, not many runtimes.
- A **unified metadata plane** that drives governance, lineage, and quality.
- A **self-serve surface** where teams add capabilities by authoring specs and metadata.
- A **composable integration layer** where connectors and adapters can be swapped without semantic
  drift.

Operational characteristics:

- Deterministic replay and PIT are guaranteed for all production datasets.
- Governance and audit are enforced by metadata, not ad-hoc code.
- Observability is data-first (events, lineage, quality signals).
- Release and promotion gates are policy-driven and automated.
