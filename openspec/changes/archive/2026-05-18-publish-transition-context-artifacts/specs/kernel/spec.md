# Delta for kernel

---

## MODIFIED Requirements

### Requirement: Transition Runs Publish Compact Workcells

Controlled transition run payloads MUST include a compact workcell projection that preserves rail,
pack, profile, mode, effect level, runtime closure, subject refs, contracts, proof ids, evidence
refs, Chronicle event, state/advice execution flags, and side-effect semantics for agent and human
consumption.

#### Scenario: workcell exposes actual local runtime semantics

- GIVEN a transition profile succeeds through the local filesystem apply closure
- WHEN the run payload is rendered as JSON
- THEN `transition_workcell` MUST include the selected rail, pack, profile, subject refs, contracts,
  proof ids, evidence refs, and runtime closure
- AND it MUST expose role-specific state and advice refs when those artifacts were produced by the
  local observe/advise runtime
- AND the run payload MUST include refs to persisted workcell and capsule artifacts written under
  the selected local evidence sink
- AND its semantics MUST mark state scanning, advice production, proof, evidence, Chronicle, and
  projection as executed
- AND its semantics MUST mark provider execution, provider persistence, and mutation as not executed

#### Scenario: workcell remains available for side-effect-free runs

- GIVEN a transition profile runs with dry-run or advise effect level
- WHEN the run payload is rendered as JSON
- THEN `transition_workcell` MUST still identify the selected plan and run context
- AND its semantics MUST keep all actual side-effect flags false

#### Scenario: transition run emits agent context capsule

- GIVEN a controlled transition run has produced a workcell
- WHEN the caller requests the capsule view
- THEN the runtime MUST emit a smaller transition context capsule with rail, pack, profile, mode,
  effect level, runtime closure, subjects, contracts, proof set ids, evidence refs, state/advice
  refs, state/advice execution flags, provider membrane status, mutation status, and next action
- AND local filesystem apply capsules MUST include deep-context refs to the persisted workcell
  artifact when that ref exists
- AND the capsule MUST NOT change run authority or imply provider execution, mutation, rollback,
  block mode, or auto mode
