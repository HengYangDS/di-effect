# Delta for package-isolation

---

## ADDED Requirements

### Requirement: Package Topology Serves The DI-Effect Kernel Grammar

Logical and physical package organization MUST be derived from the repository kernel grammar rather
than from historical location, technology family, provider brand, or command convenience. Package
placement MUST preserve the authority chain from subject to contract, IR, transition,
`EffectProgram`, handler environment, evidence, and Chronicle.

#### Scenario: semantic code lands in the package that owns the subject

- GIVEN maintainers add or migrate repository governance, capability, policy, evidence, Chronicle,
  surface, adapter, or automation code
- WHEN the code owns semantic decisions rather than presentation, provider translation, or
  automation mechanics
- THEN it MUST land in the package that owns that semantic subject or in shared contracts/core when
  it is genuinely substrate
- AND `di-effect-tooling`, `di-effect-cli`, `di-effect-surface`, or `di-effect-adapters` MUST NOT
  retain semantic ownership only because the historical implementation lived there

#### Scenario: physical package moves preserve kernel authorities

- GIVEN maintainers split, merge, move, or delete package modules
- WHEN package topology changes are proposed
- THEN the proposal MUST identify the source subject, target package owner, contract and IR
  authority, runtime effect boundary, proof closure, and deleted residue surface
- AND package moves MUST update package metadata and import-boundary contracts together
- AND forwarding shells, technology-family staging packages, or compatibility aliases MUST NOT be
  introduced as steady-state topology

#### Scenario: package README guidance rejects local execution dialects

- GIVEN a package README, package placement rule, or package metadata rationale describes where new
  code belongs
- WHEN the code belongs to a terminal implementation path
- THEN the guidance MUST route declarations to contracts, execution semantics to DI-Effect runtime
  owners, provider calls to adapters, invocation shape to surfaces, and automation to tooling
- AND the package description MUST NOT imply that a package may define a parallel execution grammar
  beside `Result`, `Effect`, `Computation`, injected handler environments, evidence, and Chronicle
