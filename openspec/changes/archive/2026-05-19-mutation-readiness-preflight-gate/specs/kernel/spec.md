# Delta for kernel

---

## MODIFIED Requirements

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

#### Scenario: mutation promotion readiness fails closed before runtime support

- GIVEN a transition preflight is asked whether mutation promotion is ready
- WHEN coordination safety, peer worktree cleanliness, rollback evidence, proof availability,
  evidence sink availability, allowed target scope, or provider membrane mutation support is missing
- THEN the preflight MUST report a blocked mutation readiness gate
- AND it MUST identify the missing gate facts without executing mutation, rollback, provider
  execution, provider persistence, or target-backend execution

#### Scenario: mutation promotion readiness can be proven by explicit gate evidence

- GIVEN a transition preflight receives explicit safe coordination, clean peers, rollback evidence,
  proof refs, evidence sink refs, allowed target scope, and a provider membrane that supports
  execution, persistence, mutation, and rollback
- WHEN the preflight evaluates mutation readiness
- THEN the preflight MUST report the gate as ready
- AND it MUST still report that no mutation was executed by the preflight itself
