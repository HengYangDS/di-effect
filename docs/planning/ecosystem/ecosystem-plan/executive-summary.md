---
Status: stable
Date: 2026-04-14
---

# Executive Summary

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Ecosystem Plan (Monorepo + Extensions)](../../archive/eco-001-ecosystem-plan.md)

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
- ScopedCache is default; HybridCache is optional via di-effect-core (dissolved).
- backports/map_backend move to di-effect-compat; core and stdlib depend on it.
- Core exposes hooks; OpenTelemetry plugin lives in di-effect-observability; extensions provide
  sinks.
- Field capabilities are absorbed into core contracts; no facade layer in core.
- Result and Effect are the only FP abstractions in core today; IO/State/Reader/Writer live in
  di-effect-core (collections.fp) with a promotion path after evidence and review.
- DolphinDB is a first-class data-platform connector via `dolphindb_step` (di-effect-data) and
  adapter support (di-effect-db).
