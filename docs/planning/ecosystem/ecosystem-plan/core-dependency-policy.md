---
Status: stable
Date: 2026-04-14
---

# Core Dependency Policy

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**:
  [Ecosystem Plan (Monorepo + Extensions)](../../archive/eco-001-ecosystem-plan.md)

Core dependencies are minimal and stable:

- di-effect-foundation (attrs via compat)
- pyrsistent, pluggy, lazy-object-proxy, typing-extensions, packaging, cachetools
- graphlib backport or networkx for graph operations

Optional dependencies in core are allowed only for plugin integrations, and must degrade to no-op
when missing.

## Compatibility Base (di-effect-foundation)

Compatibility is extracted into a minimal, stable package:

- backports, map_backend, and shared constants live in di-effect-foundation.
- core and stdlib import from `di_effect_foundation.*` directly; no forwarding-only layers.
- compat is the only public import path for these symbols.
- import from

  ```text
  di_effect_foundation.{attrs,cache,contextlib,dispatch,resources,toml,zoneinfo,metadata,map_backend,constants}
  ```

  (no root-level forwarding-only surfaces).
