# Hard Constraints and Optimization Objectives

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR_AUDIT_REPORT.md](../ADR_AUDIT_REPORT.md)

Hard constraints:

1. Python 3.6-3.13 support with compat modules and a stable dependency policy.
2. Five-layer runtime is the only core engine; no additional runtime layers or facades.
3. Core depends on compat; core does not depend on di-effect-stdlib or extensions; no core
   re-exports.
4. Deterministic behavior with explicit error boundaries and lifecycle.
5. ADRs are English-only and SSOT is explicit.
6. Core exposes Result and Effect as the only FP abstractions; Computation is a policy wrapper; FP
   adapters live in extensions.
7. Testability is mandatory: deterministic behavior, no hidden global state, isolated unit tests
   without extensions.

**Continued**: 8. Minimal app-facing surface is mandatory: default usage uses
Registry/Injector/Result with no facade. 9. Application-layer minimization patterns are mandatory:
explicit registration, typed config boundaries, and minimal bootstrap (see enterprise positioning
guide). 10. Readability, maintainability, and extensibility are non-negotiable; no god objects or
deep inheritance (guidelines). 11. Dependency policy is curated, not zero-dependency: prefer mature
packages when they reduce risk, keep core dependencies explicit and minimal. 12. Policy registry
format is TOML SSOT; Markdown Appendix A is the mirror; JSON exports are derived; YAML is
config-only (ADR-034).

Optimization objectives (ranked):

1. Correctness and determinism.
2. Testability and observability.
3. Minimal app-facing surface.
4. Readability and maintainability.
5. Flexibility and extensibility.
6. Performance (profiled).
7. Integration readiness via extensions.

---
