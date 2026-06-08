# Delta for package-isolation

---

## ADDED Requirements

### Requirement: Package Topology Convergence Uses Core Grammar

Package topology convergence MUST use the active physical package role matrix and DI-Effect kernel
grammar before adding packages, moving modules, splitting assemblies, merging assemblies, or
claiming that a package owns terminal runtime behavior.

#### Scenario: package moves name semantic owner and deletion target

- GIVEN maintainers propose to move, split, merge, or delete package modules
- WHEN the change affects runtime, governance, capability, policy, evidence, surface, adapter, or
  automation behavior
- THEN the change MUST name the subject id, current package, target package, semantic owner,
  contract or IR owner, effect boundary when runtime behavior is involved, import-boundary update,
  package metadata update, proof command, and deletion target
- AND the change MUST NOT introduce forwarding shells, alias packages, compatibility wrappers, or
  technology-family staging packages as steady-state topology

#### Scenario: governance runtime semantics stay in governance over core services

- GIVEN a governance runtime path scans state, plans transitions, writes evidence, emits events,
  publishes projections, or writes Chronicle candidates
- WHEN maintainers place or migrate that runtime behavior
- THEN semantic governance decisions MUST live in `di-effect-governance` or a shared contract/core
  owner when genuinely substrate
- AND the runtime path MUST lower through `Result`, `Computation` or `EffectProgram`, injected
  handler environment, core `Clock`, core `EventBus`, evidence boundary, and Chronicle boundary
- AND `di-effect-cli`, `di-effect-tooling`, `di-effect-surface`, `di-effect-adapters`, and
  `di-effect-observability` MUST NOT own governance meaning because they initiate, automate,
  project, adapt, or observe it

#### Scenario: surfaces and adapters stay non-semantic

- GIVEN parser shells, MCP tools, API surfaces, hosted-agent bridges, provider SDK clients, or
  provider payload translators need behavior
- WHEN the behavior contains semantic decisions
- THEN the surface or adapter MUST delegate to the subject owner package through a typed contract,
  IR, `Computation`, or `EffectProgram`
- AND provider payloads, CLI callback defaults, MCP resource shapes, or hosted-agent memory MUST NOT
  become the semantic source of truth

#### Scenario: tooling automation does not own repo meaning

- GIVEN docs operations, OpenSpec helpers, package checks, generated registries, formatters, release
  tools, or local automation flows create or update repository artifacts
- WHEN those tools encode decisions about governance, package ownership, capability semantics,
  provider admission, quality meaning, or runtime support
- THEN the semantic decision MUST be represented in specs, contracts, ADRs, blueprints, or owner
  registries outside the tool implementation
- AND `di-effect-tooling` MUST remain the automation mechanism rather than the authority for that
  meaning

#### Scenario: new packages require deletion proof

- GIVEN maintainers propose a new `di-effect-*` package or resurrect a retired package boundary
- WHEN the proposal is reviewed
- THEN it MUST prove that existing owners cannot hold the subject without creating split authority
- AND it MUST name the duplicated owner, wrapper, compatibility surface, or local execution dialect
  that will be deleted
- AND a clean package name, technology family, provider brand, or convenience import path MUST NOT
  be sufficient admission evidence

#### Scenario: package guidance remains agentic and token-lean

- GIVEN package README guidance, subject cards, generated package maps, or agent-facing capsules
  describe where to edit
- WHEN agents or humans use that guidance to localize work
- THEN the guidance MUST name the package role, semantic owner, allowed roots, proof closure, and
  forbidden ownership in bounded form
- AND it MUST reduce repository search scope rather than duplicating package role prose across many
  documents
