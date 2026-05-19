# Delta for kernel

---

## MODIFIED Requirements

### Requirement: Kernel Defines One Dual-Rail Governance And Capability Fabric

The repository kernel MUST define current-epoch architecture as one DI+Effect fabric with a
system/governance rail and a capability rail sharing the same lower contract, IR, Effect,
runtime-plan, evidence, and Chronicle substrate.

#### Scenario: mutation preflight emits a promotion contract

- GIVEN a transition preflight evaluates mutation promotion readiness
- WHEN it emits a readiness payload
- THEN the payload MUST include a fail-closed promotion contract with required gate ids, ready gate
  ids, blocked gate ids, evidence refs, blocker refs, and promotion status
- AND the contract MUST state that current-LTS mutation execution is not enabled by the preflight
  itself
- AND the contract MUST remain read-only and MUST NOT execute mutation, rollback, provider
  execution, or provider persistence

#### Scenario: mutation pilot remains synthetic until runtime gates close

- GIVEN all mutation readiness gates are supplied as explicit evidence
- WHEN the preflight reports promotion readiness
- THEN it MAY report synthetic preflight readiness
- BUT it MUST keep the pilot mode scoped to synthetic preflight only
- AND it MUST report that no mutation was executed
