# Background

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-001-IMMUTABILITY.md](../ADR-001-IMMUTABILITY.md)

di-effect-core manages the registry, dependency graph, execution plan, and Scope lifecycle. Core
data structures must satisfy **version semantics**, **concurrent reads**, and **cache-key
stability**, while supporting **long-term evolution (10 years)** and **canary/hot updates** in
enterprise contexts.

Immutable structures provide structural sharing, traceability, and concurrency safety, making them a
reasonable core foundation.

---
