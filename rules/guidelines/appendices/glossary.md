# Glossary

- **ADR**: [Architecture Decision Record](../../../docs/adr/README.md); a short document capturing
  a key decision, rationale, and
  consequences.

- **Artifact root**: The `var/` tree where all generated outputs and tool state must live; see
  [Artifact Paths](artifact_paths.md).

- **Compat boundary**: The single import path for backports and shims; callers must not
  version-check directly; see
  [ADR-032 Compatibility Base Boundary](../../../docs/adr/accepted/adr-032-compatibility-base-boundary.md).

- **DI**: Dependency Injection; components declare dependencies and an injector provides them.
- **DRY**: Don't Repeat Yourself; eliminate redundant knowledge and duplicated logic.
- **Gate**: A required check or policy that must pass before merge/release.
- **MECE**: Mutually Exclusive, Collectively Exhaustive; categories must not overlap and must fully
  cover the domain.

- **Runbook**: A canonical, versioned set of commands for repeatable ops and verification; see the
  [Runbook Registry](../../../docs/guides/reference/runbook-registry.md).

- **SSOT**: Single Source of Truth; one authoritative place for a fact or policy; see
  [docs/](../../../docs/README.md).

- **TypeVar registry**: The central registry for shared TypeVars to prevent redefinition and drift;
  see
  [`packages/di-effect-core/src/di_effect_core/types.py`](../../../packages/di-effect-core/src/di_effect_core/types.py).
