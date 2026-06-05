---
Status: stable
Date: 2026-04-14
---

# Executive Summary

- **Status**: Archived
- **Last Updated**: 2026-03-01
- **Reference map**:
  [Ecosystem Plan (Monorepo + Extensions)](../../archive/eco-001-ecosystem-plan.md)

This plan defines the full di-effect ecosystem with a strict core and a wide extension landscape.
The five-layer core architecture remains the only runtime engine. Field capabilities are absorbed
into core contracts with no facade layer and no separate package. Extensions are tiered to keep
dependencies clear and optional.

Key outcomes:

- Core remains the runtime and semantic foundation (five layers + DSL).

  - Field capabilities are absorbed into core contracts (no facade, no separate package).

- Stdlib is split from core to avoid dependency inflation and cycles.
- A 27-package extension panorama is defined with tiered dependency rules.

## Decision Summary

- DepKey is explicit TypeKey or NameKey to prevent collisions and ambiguity.
- SESSION scope is part of core.
- ScopedCache is default; HybridCache is optional via `di-effect-adapters[redis]`.
- Python 3.12 stdlib imports are direct; `map_backend` lives in `di-effect-core`.
- Core exposes hooks; OpenTelemetry plugin lives in di-effect-observability; extensions provide
  sinks.
- Field capabilities are absorbed into core contracts; no facade layer in core.
- Result, Effect, and the IO/State/Reader/Writer computation algebra now live in core; avoid
  recreating a separate FP package shell.
- DolphinDB is a first-class data-platform connector via `dolphindb_step` (di-effect-data) and
  adapter support (di-effect-adapters).
