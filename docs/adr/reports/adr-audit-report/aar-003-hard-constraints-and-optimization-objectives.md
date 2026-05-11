---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Hard Constraints and Optimization Objectives

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

Hard constraints:

1. Python 3.6-3.13 support with python portability modules and a stable dependency policy.
1. Five-layer runtime is the only core engine; no additional runtime layers or facades.
1. Core depends on compat; core does not depend on di-effect-stdlib or extensions; core adds no
   forwarding surfaces.
1. Deterministic behavior with explicit error boundaries and lifecycle.
1. ADRs are English-only and SSOT is explicit.
1. Core exposes Result and Effect as the only FP abstractions; Computation is a policy wrapper; FP
   adapters live in extensions.
1. Testability is mandatory: deterministic behavior, no hidden global state, isolated unit tests
   without extensions.

**Continued**: 8. Minimal app-facing surface is mandatory: default usage uses
Registry/Injector/Result with no facade. 9. Application-layer minimization patterns are mandatory:
explicit registration, typed config boundaries, and minimal bootstrap (see enterprise positioning
guide). 10. Readability, maintainability, and extensibility are non-negotiable; no god objects or
deep inheritance (guidelines). 11. Dependency policy is curated, not zero-dependency: prefer mature
packages when they reduce risk, keep core dependencies explicit and minimal. 12. Policy registry
format is TOML SSOT; Markdown Policy DSL - Metadata Keys is the mirror; JSON exports are derived;
YAML is config-only (ADR-034).

Optimization objectives (ranked):

1. Correctness and determinism.
1. Testability and observability.
1. Minimal app-facing surface.
1. Readability and maintainability.
1. Flexibility and extensibility.
1. Performance (profiled).
1. Integration readiness via extensions.
