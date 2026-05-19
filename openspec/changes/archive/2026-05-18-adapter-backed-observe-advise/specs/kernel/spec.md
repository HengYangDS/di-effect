# Delta for kernel

---

## MODIFIED Requirements

### Requirement: Transition Runs Use Controlled Effect Levels

The shared transition runtime MUST expose effect levels as an explicit pack contract and MUST fail
closed before proof, provider, evidence, Chronicle, projection, or mutation side effects when the
selected pack does not support the requested effect level.

#### Scenario: apply is blocked without an execution closure

- GIVEN a transition profile resolves to a current governance or capability pack
- AND the pack declares only `dry-run` and `advise` effect levels
- WHEN `di-effect repo transition run --profile profile.json --effect-level apply` is evaluated
- THEN the controlled run MUST return a blocked transaction envelope
- AND it MUST report that `apply` is unsupported for the selected pack
- AND it MUST NOT execute proofs, providers, evidence writes, Chronicle writes, projections, or
  mutations

#### Scenario: projection-only dry-run and advise stay side-effect-free

- GIVEN a transition profile resolves to a current governance or capability pack
- WHEN the profile is run with `dry-run` or projection-only `advise` effect level
- THEN the run MUST emit a succeeded controlled transaction envelope
- AND it MUST keep all runtime side-effect flags false

#### Scenario: explicit local filesystem advise runs bounded adapters

- GIVEN a transition profile resolves to a current governance or capability pack that supports
  `advise`
- WHEN
  `di-effect repo transition run --profile profile.json --effect-level advise --filesystem-runtime`
  is invoked
- THEN the runtime MUST execute only the explicit local filesystem adapter closure
- AND it MUST write bounded state snapshot and advice JSON refs before evidence publication
- AND it MAY execute declared local proof commands as bounded local proof evidence
- AND it MUST write local evidence, Chronicle-ready event, and projection JSON
- AND it MUST publish compact workcell and capsule refs beside the local evidence sink
- AND it MUST report provider execution, provider persistence, mutation, rollback, block, and auto
  behavior as not executed or unsupported

### Requirement: Transition Runs Publish Compact Workcells

Controlled transition run payloads MUST include a compact workcell projection that preserves rail,
pack, profile, mode, effect level, runtime closure, subject refs, contracts, proof ids, evidence
refs, Chronicle event, state/advice execution flags, and side-effect semantics for agent and human
consumption.

#### Scenario: workcell exposes actual local runtime semantics

- GIVEN a transition profile succeeds through the local filesystem apply or advise closure
- WHEN the run payload is rendered as JSON
- THEN `transition_workcell` MUST include the selected rail, pack, profile, subject refs, contracts,
  proof ids, evidence refs, and runtime closure
- AND it MUST expose role-specific state and advice refs when those artifacts were produced by the
  local observe/advise runtime
- AND the run payload MUST include refs to persisted workcell and capsule artifacts written under
  the selected local evidence sink
- AND its semantics MUST mark state scanning, advice production, evidence, Chronicle, and projection
  as executed
- AND its semantics MUST mark proof as executed only when proof refs were produced by local proof
  commands
- AND its semantics MUST mark provider execution, provider persistence, and mutation as not executed

#### Scenario: workcell remains available for projection-only runs

- GIVEN a transition profile runs with dry-run or projection-only advise effect level
- WHEN the run payload is rendered as JSON
- THEN `transition_workcell` MUST still identify the selected plan and run context
- AND its semantics MUST keep all actual side-effect flags false
