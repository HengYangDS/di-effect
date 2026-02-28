# ADR Audit Report: Minimal App Workflow and Anti-Patterns

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [ADR_AUDIT_REPORT.md](../ADR_AUDIT_REPORT.md)

Minimal workflow:

1. Define providers with explicit type hints.
1. Register dependencies or use the constructor decorator.
1. Run or resolve; handle Result (business errors) or framework exceptions at the boundary.

Anti-patterns:

- Implicit auto-registration in core.
- Mixing TypeKey and NameKey without explicit aliasing.
- Using optional integrations in core code paths.
- Relying on core re-exports for compat/backports instead of `di_effect_compat`.
- Re-exporting stdlib or extension APIs from core (boundary erosion).
- Catching exceptions inside core combinators.
- Metaphor-first wrappers that obscure core DI semantics.
