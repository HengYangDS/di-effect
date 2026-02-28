# Extensibility Contract

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_OVERVIEW.md](../02_OVERVIEW.md)

> **Goal**: Enable infinite integrations without changing core semantics.

Key takeaways:

- Core stays stable; extensions carry change.
- Optional dependencies live outside the core.
- Metadata schemas evolve with backward-compatible defaults.

Rules:

- New integrations live in extensions or adapters, not core.
- Core APIs remain stable; extensions are additive and versioned.
- Metadata schemas evolve with backward-compatible defaults.
- Optional dependencies load at extension boundaries.

---
