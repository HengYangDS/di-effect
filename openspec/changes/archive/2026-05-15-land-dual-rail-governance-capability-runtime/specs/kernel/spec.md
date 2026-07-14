# Delta for kernel

---

## ADDED Requirements

### Requirement: Kernel Defines One Dual-Rail Governance And Capability Fabric

The repository kernel MUST define current-epoch architecture as one DI+Effect fabric with a
system/governance rail and a capability rail sharing the same lower contract, IR, Effect,
runtime-plan, evidence, and Chronicle substrate.

#### Scenario: governance and capability rails share the same execution grammar

- GIVEN a system/governance transition or a capability transition is authored
- WHEN the transition is prepared for execution or projection
- THEN it MUST be explainable through the shared chain:
  `subject or capability spec -> contract -> IR -> Effect or Computation -> runtime plan or compiled
  source -> adapter or worker -> outcome -> evidence -> Chronicle -> evolve`
- AND the rail distinction MUST describe subject ownership, not a separate semantic kernel

#### Scenario: design decisions cite documentation and code evidence

- GIVEN a design decision changes kernel, governance, capability, runtime, proof, or current-vs-
  target semantics
- WHEN the decision is recorded
- THEN it MUST cite at least one tracked documentation authority
- AND it MUST cite at least one current code or configuration authority
- AND decisions without both forms of evidence MUST remain proposals, not current implementation
  claims

### Requirement: Governance Runtime Closes Planning To Evidence Through Injected Capabilities

The governance rail MUST evolve from planning-only Effects into an explicit transition runtime that
composes subject resolution, planning, mutation, proof execution, Chronicle persistence, and
projection publishing through injected capabilities.

#### Scenario: planning-only governance is not reported as complete runtime support

- GIVEN `plan_governance_transition()` can build a `GovernancePlan`
- WHEN docs, CLI output, or design artifacts describe governance support
- THEN they MUST NOT claim full governance runtime support until mutation, proof execution,
  Chronicle persistence, and projection publishing have one governed runtime path
- AND incomplete runtime slices MUST remain visible as implementation gaps

#### Scenario: governance execution remains adapter-backed

- GIVEN a governed transition needs scanning, mutation, proof execution, Chronicle persistence, or
  projection publishing
- WHEN the governance runtime executes the transition
- THEN each effectful capability MUST be injected as a replaceable adapter
- AND the governance package MUST own semantic composition rather than CLI, MCP, CI, or tool
  surfaces reimplementing governance logic locally

### Requirement: Current Epoch Uses Python 3.12 Implementation Boundaries

The current epoch MUST use Python 3.12-compatible syntax and the active package topology after the
Python-floor activation gate changes the implementation contract.

#### Scenario: P312 targets stay target design before activation

- GIVEN a target-design document selects Python `>=3.12` technologies, package repartition,
  destructive root layout changes, or modern-only tooling
- WHEN current-epoch implementation work is planned or executed
- THEN those selections MAY become implementation inputs only after a scoped OpenSpec and proof
  close the relevant activation gates
- AND current tracked Python code MUST continue to satisfy the Python 3.12 epoch policy
- AND root `scripts/` surfaces MUST NOT be recreated as implementation shortcuts

### Requirement: Dual-Rail Public Experience Uses Profiles Packs Modes And Evidence

The public governance and capability experience MUST expose profiles, packs, explicit run modes,
proof, and evidence rather than requiring users to understand internal package topology, carrier
files, or adapter wiring before they can declare useful work.

#### Scenario: users can operate through the shared mental model

- GIVEN a user wants to govern a project or run a capability
- WHEN the user enters through CLI docs, command output, or the Python API
- THEN the primary flow MUST be explainable as `Declare -> Compile -> Run -> Prove -> Evolve`
- AND advanced internal objects MAY be visible for inspection but MUST NOT be required as the first
  authoring concept

#### Scenario: external project governance uses profiles rather than repo topology

- GIVEN a target project does not use the di-effect package layout or command plane
- WHEN di-effect governance is applied to that project
- THEN the governance runtime MUST use project profiles, subject maps, policy profiles, proof
  profiles, and evidence sinks to adapt to that project
- AND it MUST NOT assume the target project has adopted this repository's internal topology

### Requirement: Mutation-Capable Governance Requires Coordination Preflight Closure

Governance runtime modes that can mutate, block, or auto-apply changes MUST depend on bounded
coordination carriers and fail-closed mutation preflight.

#### Scenario: block or auto mode is not promoted over unsafe coordination state

- GIVEN live coordination carriers are unbounded, stale presence can remain live, peer dirty
  worktrees are not detected, or mutation-disabled state is not projected
- WHEN a governance runtime implementation is planned or documented
- THEN observe/advise behavior MAY be developed
- BUT block or auto mutation behavior MUST NOT be reported as promotable runtime support
- UNTIL coordination carrier bounding, stale-presence archival, dirty-peer preflight, and
  mutation-disabled enforcement are closed into the current branch
