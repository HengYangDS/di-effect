# Distributed Result Boundaries

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - Distributed
  Compute](../01_DISTRIBUTED_COMPUTE.md)

> **Goal**: Preserve Result semantics under distributed execution.

Key takeaways:

- `Result` remains the boundary type; adapters unwrap at orchestration edges.
- Failures are safe-encoded; payloads stay small.
- Large data is referenced or materialized, not returned.

Rules:

- Distributed tasks return `Result` where possible; adapters unwrap only at orchestrator boundaries.
- Exceptions inside remote tasks map to `Failure` with safe-encoded error payloads.
- `Result.success` values stay small; large payloads use object stores or dataset sinks.

Notes:

- Dask futures and Ray object refs should carry references, not full payloads.
- Use `inputs/outputs` to materialize large data.
