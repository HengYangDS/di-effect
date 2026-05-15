# Delta for kernel

---

## MODIFIED Requirements

### Requirement: Transition Runs Publish Compact Workcells

Controlled transition run payloads MUST include a compact workcell projection that preserves rail,
pack, profile, proof, provider membrane, side-effect, and evidence semantics.

#### Scenario: transition run emits agent context capsule

- GIVEN a controlled transition run has produced a workcell
- WHEN the caller requests the capsule view
- THEN the runtime MUST emit a smaller transition context capsule with rail, pack, profile, mode,
  effect level, runtime closure, subjects, contracts, proof set ids, evidence refs, provider
  membrane status, mutation status, and next action
- AND the capsule MUST NOT change run authority or imply provider execution, mutation, rollback,
  block mode, or auto mode
