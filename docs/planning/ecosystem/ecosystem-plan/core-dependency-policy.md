---
Status: stable
Date: 2026-05-22
---

# Core Dependency Policy

- **Status**: Active
- **Last Updated**: 2026-05-22
- **Reference map**:
  [Ecosystem Plan (Monorepo + Extensions)](../../archive/eco-001-ecosystem-plan.md)

Core dependencies are explicit and package-local. Python 3.12 is the active runtime floor, so
stdlib APIs are imported directly and no compatibility package owns backports or facade imports.

## Core Runtime Dependencies

`di-effect-core` owns only dependencies needed by core runtime semantics:

- value-object and typing metadata: `attrs`, `typing-extensions`, `packaging`
- immutable data and map backend policy: `pyrsistent`
- plugin/runtime support: `pluggy`, `lazy-object-proxy`
- bounded cache/resilience support: `cachetools`

Optional extras remain capability-specific. The `immutables` extra belongs to `di-effect-core`
because `di_effect_core.runtime.maps.backend` owns backend selection.

## Boundary Rules

- Packages declare the third-party dependencies they import.
- Stdlib helpers use stdlib module names directly.
- `di_effect_foundation` source trees and imports are retired and must not reappear in active
  package, example, or metadata surfaces.
- New shared helpers must live in the package that owns their semantics, not in a generic
  compatibility layer.
