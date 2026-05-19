# Delta for kernel

---

## MODIFIED Requirements

### Requirement: Kernel Defines One Dual-Rail Governance And Capability Fabric

The kernel MUST define governance and capability as two rails over the same transition substrate,
with governance controlling authority and mutation, and capability controlling usable work output.

#### Scenario: mutation preflight emits compact gate summary refs

- GIVEN a transition preflight evaluates mutation promotion readiness
- WHEN it emits a readiness payload
- THEN the payload MUST include a compact gate summary with gate counts, ready gate ids, blocked
  gate ids, evidence refs, blocker refs, and promotion status
- AND the summary MUST remain a read-only audit projection that does not execute mutation, rollback,
  provider execution, provider persistence, or target-backend execution
