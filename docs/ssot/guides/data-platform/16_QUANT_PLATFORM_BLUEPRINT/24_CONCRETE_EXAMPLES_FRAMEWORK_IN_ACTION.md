# Concrete Examples (Framework in Action)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Show how the framework executes real pipelines.

Example A: tick to minute to memmap (L1 + export)

- Ingest tick -> minute aggregation -> publish minute_base + patch -> export memmap.
- The same PipelineSpec runs locally and exports to Dagster for production.
- Evidence: `examples/advanced_production/streaming.py`.

Example B: fundamentals PIT + daily factors (L3)

- Snapshot + CDC -> ODS zipper -> PIT query -> factor calculation -> export.
- Ensures as-of correctness for backtests and audits.
- Evidence: `examples/advanced_production/monitoring.py`.

Example C: intraday news and analyst notes (L2 patch)

- Ingest news -> enrich -> attach to symbol/time -> patch minute metadata table.
- L1 stays fast; L2 delivers context and is corrected by PIT later.
