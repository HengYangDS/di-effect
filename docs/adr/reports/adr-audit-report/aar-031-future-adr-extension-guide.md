---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Future ADR Extension Guide

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

1. Confirm the concept is not already defined (SSOT check in ADRs and core docs).
1. Apply the Rule of Three; avoid abstraction before the third duplication.
1. Classify the change as **core** or **extension**; core changes must preserve the five-layer
   engine and Result/Effect boundary.
1. For extension DSLs or adapters, add extension-level ADRs and keep core unchanged; define metadata
   schema, validation mode, and parity tests.
1. Update the policy registry (SSOT) and regenerate Policy DSL - Metadata Keys as the mirror; update
   optional JSON exports if present; document conflict rules and runtime context normalization.
1. Use the [ADR Template](../../templates/adr-template.md) and capture constraints, boundaries,
   acceptance gates, and migration notes if breaking.
1. Ensure minimal app-facing surface and testability are explicitly preserved; document any added
   steps for application code.
1. Validate app-layer minimization patterns ([Application-Layer Minimization Patterns - SSOT][ref-1]

   - [Core Code Examples - Application Patterns][ref-2]) remain satisfied; update guides if the
     relevant scope requires it.

**Continued**: 9. Reference existing ADRs instead of duplicating semantics (MECE/DRY). 10. Update
[ADR Index](../../adr-index.md) and
[ADR: Dependency Map - di-effect-core](../../adr-dependency-map.md) with reading order and
dependencies. 11. Keep ADRs English-only and scoped to core vs extension boundaries.

---

## ADR Seed Template - Minimal

Use this minimal seed to keep new ADRs consistent and enforce rollback discipline:

```text
Title:
Scope: Core | Extension
Type: New | Update | Deprecation
Problem:
Decision:
Constraints:
Non-goals:
SSOT owner and references:
Compatibility impact:
App-layer impact:
Migration + rollback plan:
Acceptance gates (performance checks):
```

Trigger checklist (create an ADR if any apply):

- Core semantics or boundary change (Result/Effect/Computation/Injector)
- Public API change or new error type
- Python-portability boundary change (compat/stdlib/extensions)
- Performance budget or observability contract change
- New extension DSL or adapter contract

[ref-1]: ../../../guides/usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot
[ref-2]: ../../../guides/usage/application-patterns.md
