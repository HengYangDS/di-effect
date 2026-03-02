# Architecture Assessment

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Evaluate the architecture and the extension package layout.

Key points:

- The kernel is small and stable (core, compat, stdlib) and all integrations live in extensions.
- Data platform DSL, orchestration adapters, governance, and observability are additive, not
  intrusive.
- Package layering is sensible: domain packages depend on core, not the other way around.

Package grouping (condensed):

| Group            | Packages (examples)                                                 | Role                              | Assessment                                   |
| ---------------- | ------------------------------------------------------------------- | --------------------------------- | -------------------------------------------- |
| Kernel           | di-effect-core, di-effect-compat, di-effect-stdlib                  | deterministic runtime             | clear boundaries, good stability             |
| Platform DSL     | di-effect-data, di-effect-dataeng                                   | spec + policy + data workflows    | reasonable split between DSL and engineering |
| Orchestration    | di-effect-orchestration                                             | scheduler adapters                | correct isolation of schedulers              |
| Governance + obs | di-effect-governance, di-effect-observability, di-effect-security   | audit, lineage, access control    | good separation, avoid cross-coupling        |
| Integration      | di-effect-db, di-effect-cloud, di-effect-api, di-effect-stream      | IO, storage, messaging            | aligned to adapter model                     |
| Compute          | di-effect-distributed, di-effect-dataframe                          | distributed compute, dataframe IO | optional by design                           |
| Other            | di-effect-events, di-effect-reactive, di-effect-saga, di-effect-web | optional patterns                 | ok as long as kept optional                  |

Risks to watch:

- Extension sprawl can create overlap. Enforce package metadata policy and direct-import rules.
- Governance and observability need strong versioning discipline because they cut across services.
- Ensure adapters do not leak vendor runtime behavior into core semantics.
