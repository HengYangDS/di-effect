# Dao -> Fa -> Shu -> Yong Map

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../02_OVERVIEW.md)

> **Goal**: Bind first principles to the data platform reference scenario.

Dao (invariants):

- Single runtime truth: Result/Effect/Computation is the only execution engine.
- Deterministic compile: spec -> graph -> plan is stable and repeatable.
- Explicit boundaries: dependencies, scopes, and policies are declared, not inferred.
- Observability contract: hooks/events emit structured data, not log text.
- No shadow models: DSL/adapters never introduce parallel semantics.

Fa (runtime contracts):

- Effect runtime: Result/Effect/Computation define execution semantics.
- DI graph: DepKey + DependencyGraph define wiring and lifecycle boundaries.
- Scope + policy: runtime context and enforcement live in core.
- Event envelope: uniform schema for observability and audit.

Shu (composition tools):

- Spec layer: PipelineSpec/StepSpec + MetadataPolicy are the platform model.
- Plan layer: spec compilation + plan runner are the execution bridge.
- Adapter layer: db/stream/cloud/orchestration connectors remain external.
- Utility layer: compat + stdlib enable safe, ergonomic composition.

Yong (data platform solutions):

- Ingestion + PIT/CDC + backfill as spec-driven pipelines.
- Quality, governance, and lineage as metadata-backed gates.
- Serving exports and BI handoff as adapter-owned workflows.

Common substrate across scenarios:

- ML, strategy research, BI, and AI reuse the same spec/plan/runtime substrate.
- Data platform is the reference scenario because it exercises every layer.
- See [Full Picture and Progress Control](../../../../planning/00/04_FULL_PICTURE_PROGRESS.md) for
  the
  full map.
