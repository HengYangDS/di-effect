# Background

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-029-MAPBACKEND_STRATEGY.md](../ADR-029-MAPBACKEND_STRATEGY.md)

Core data structures use a map abstraction for high-frequency lookup and updates. Enterprise
environments require a fast backend when available, with a deterministic fallback when C extensions
are unavailable.

A single MapBackend policy avoids drift, ensures consistent semantics, and enables diagnostics that
detect backend differences across nodes.

---
