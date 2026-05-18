# Delta for kernel

---

## MODIFIED Requirements

### Requirement: Local Filesystem Apply Closure

The shared transition runtime MUST support an explicit local filesystem apply closure that writes a
bounded state snapshot and advice JSON, executes declared proof commands, and writes local evidence,
Chronicle-ready event, and projection JSON without executing providers, persisting provider state,
mutating repository files outside the explicit evidence sink, rolling back, or promoting block or
auto behavior.

#### Scenario: apply runs only through explicit filesystem closure

- GIVEN a transition profile resolves to a current governance or capability pack that supports
  `apply`
- WHEN
  `di-effect repo transition run --profile profile.json --effect-level apply --filesystem-runtime`
  is invoked
- THEN the runtime MUST execute only the local filesystem adapter closure selected by the profile
- AND it MUST write bounded state snapshot and advice JSON refs before the proof/evidence closure
- AND it MUST execute only the profile's declared local proof commands
- AND it MUST write local evidence, Chronicle-ready event, and projection JSON
- AND it MUST report state scanning, advice production, proof, evidence, Chronicle, and projection
  side effects as executed
- AND it MUST report provider execution, provider persistence, mutation, rollback, block, and auto
  behavior as not executed or unsupported

#### Scenario: apply remains blocked without filesystem runtime

- GIVEN a transition profile resolves to a current governance or capability pack that supports
  `apply`
- WHEN `di-effect repo transition run --profile profile.json --effect-level apply` is invoked
- THEN the controlled transaction MUST block before state, advice, proof, evidence, Chronicle,
  projection, provider, or mutation side effects
- AND the diagnostics MUST state that apply requires explicit local filesystem runtime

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
  execution flags, provider membrane status, mutation status, and next action
- AND the capsule MUST NOT change run authority or imply provider execution, mutation, rollback,
  block mode, or auto mode
