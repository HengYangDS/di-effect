---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Decision Precedence

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

Resolve conflicts in this order:

1. [Guidelines](../../../../rules/guidelines.md)
1. [ADR Index](../../adr-index.md)
1. Policy registry ([`di_effect_data/pkgdata/policy/registry.toml`][ref-1]) for metadata keys
   (SSOT); [Policy DSL - Metadata Keys][ref-2] is the documentation mirror; optional
   machine-readable exports are derived from the policy registry.
1. [`pyproject.toml`](../../../../pyproject.toml) for dependency ranges and extras;
   [`tox.ini`](../../../../tox.ini) for the Python support matrix.
1. [Ecosystem Plan (Monorepo + Extensions)][ref-3]
1. [Framework Overview](../../../architecture/framework-overview.md)
1. [Guides Index](../../../guides/README.md)

Guides are human-facing mirrors; the data-platform guide set
([Data Platform Guide](../../../guides/data-platform/README.md),
[Data Platform Overview](../../../guides/data-platform/data-platform-overview.md),
[Data Platform DSL](../../../guides/data-platform/dsl.md),
[Data Platform Adapters](../../../guides/data-platform/adapters.md),
[Data Platform Appendix](../../../guides/data-platform/appendix.md)) is the intended source for
pipeline DSL and orchestration usage and mirrors ADR-034/ADR-035. If a consolidated
`DATA_PLATFORM_DSL_AND_ORCHESTRATION.md` is introduced in a follow-up change, it must be derived
from this set and must not introduce new semantics. The policy registry
([`di_effect_data/pkgdata/policy/registry.toml`][ref-4]) is the key-level SSOT for metadata keys;
[Policy DSL - Metadata Keys][ref-5] is the generated documentation mirror and must not be edited by
hand. ADR-034/ADR-035 own schema, precedence, and validation mode. Application-layer minimization
patterns are documented in [Enterprise Positioning][ref-6] and
[Code Examples](../../../guides/usage/code-examples.md); they are operational guidance aligned to
ADRs. Machine-readable exports are optional and derived from the policy registry.

[ref-1]: ../../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
[ref-2]: ../../../guides/data-platform/appendix.md#policy-dsl---metadata-keys
[ref-3]: ../../../planning/archive/eco-001-ecosystem-plan.md
[ref-4]: ../../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
[ref-5]: ../../../guides/data-platform/appendix.md#policy-dsl---metadata-keys
[ref-6]: ../../../guides/usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot
