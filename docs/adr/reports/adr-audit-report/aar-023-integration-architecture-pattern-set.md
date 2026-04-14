---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Integration Architecture Pattern Set

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

Each adapter follows a standard contract and remains protocol-first and compositional (avoid deep
inheritance and keep the surface small). The list below captures principles; the Adapter Template is
the step-by-step checklist.

1. **Provider mapping**: external resources map to DepKey with explicit key type.
1. **Scope mapping**: adapter declares lifecycle expectations (singleton, request, session).
1. **Boundary mapping**: operational failures raise core exceptions; business failures use Result.
1. **Observability mapping**: adapter emits core hook payloads; exporters remain extensions.
1. **Dependency gating**: optional dependencies are lazy and version-checked at first use.
1. **Policy mapping**: precedence and conflict rules are deterministic; strict in CI; runtime warns
   and preserves unknown keys.
1. **Runtime context normalization**: standardize run_id, task_id, schedule_time, attempt,
   upstream_tasks.

**Continued**: 8. **Deterministic export ordering**: stable ordering and identifiers; parity tests
enforce equivalence. 9. **Metadata governance**: policy registry is the key-level SSOT; \[Policy DSL

- Metadata Keys\](../../../guides/data-platform/appendix.md#policy-dsl---metadata-keys) is the
  mirror; validation runs in CI;
  optional exports are derived from the policy registry.
