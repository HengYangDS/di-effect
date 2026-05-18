# Delta for kernel

---

## ADDED Requirements

### Requirement: Gate A Runtime Payloads Are Stable And Honest

Gate A transition runtime outputs MUST expose stable schema identity, compact summary support, and
explicit unsupported-mode posture without implying mutation, block, auto, or rollback support.

#### Scenario: external governance JSON carries Gate A posture

- GIVEN an external governance profile is run through observe or advise mode
- WHEN `di-effect repo governance external-run` emits JSON
- THEN the payload MUST include a Gate A schema version
- AND it MUST preserve run id, plan id, profile id, subject ids, backend refs, and evidence refs
- AND it MUST include runtime support flags that mark mutation, block, auto, and rollback as
  unsupported unless those capabilities are implemented by a follow-up governed change
- AND it MUST state whether proof execution actually ran through an injected adapter

#### Scenario: summary output stays compact and evidence-oriented

- GIVEN a user or agent requests compact output
- WHEN `di-effect repo governance external-run --output summary` completes
- THEN the command MUST emit a bounded summary with schema, status, profile, mode, subjects,
  evidence-ref count, mutation execution state, and proof execution state
- AND it MUST reference evidence by path rather than embedding full evidence payloads

#### Scenario: filesystem adapter payloads identify their schema

- GIVEN filesystem runtime adapters write state, proof, evidence, Chronicle-ready event, or
  projection JSON
- WHEN those files are inspected outside the running process
- THEN each file MUST include a schema version for its adapter payload type
- AND that schema version MUST NOT imply provider persistence or mutation support
