---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: First-Principles Frame

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

1. DI builds object graphs deterministically from explicit contracts.
1. Effect makes side effects explicit, composable, and testable.
1. Identity and lifecycle semantics are explicit, stable, and audit-friendly.
1. The core stays minimal; extensions carry optional breadth.
1. The default path is observable, testable, and simple for application developers.
1. Performance claims require measurement; zero-overhead in hot paths is a gate, not a wish.
1. Specifications and adapter exports are deterministic and preserve core semantics.
