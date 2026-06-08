## ADDED Requirements

### Requirement: Tooling Core Effect Substrate Is Registered As Core-Authority Evidence

Runtime-heavy proof-lane policy substrates MUST be declared in tooling core-authority policy when
they are discovered under governed runtime roots.

#### Scenario: core-backed effect substrate is converged authority evidence

- GIVEN `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/effect_substrate`
  imports core computation, planning, and event families directly
- WHEN tooling core-authority governance scans runtime-heavy policy lanes
- THEN `.config/tooling/repo/tooling_core_authority.toml` MUST declare the effect-substrate lane
  explicitly
- AND the lane MAY be marked converged only while it continues to import the required core families
  directly
