---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Minimal App Workflow and Anti-Patterns

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

Minimal workflow:

1. Define providers with explicit type hints.
1. Register dependencies or use the constructor decorator.
1. Run or resolve; handle Result (business errors) or framework exceptions at the boundary.

Anti-patterns:

- Implicit auto-registration in core.
- Mixing TypeKey and NameKey without explicit aliasing.
- Using optional integrations in core code paths.
- Relying on core forwarding surfaces for compat/backports instead of `di_effect_compat`.
- Forwarding stdlib or extension APIs through core (boundary erosion).
- Catching exceptions inside core combinators.
- Metaphor-first wrappers that obscure core DI semantics.
