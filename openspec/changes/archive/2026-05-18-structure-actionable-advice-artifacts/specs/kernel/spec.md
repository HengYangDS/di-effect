# Delta for kernel

---

## MODIFIED Requirements

### Requirement: Gate A Runtime Payloads Are Stable And Honest

Gate A transition runtime outputs MUST expose stable schema identity, compact summary support, and
explicit unsupported-mode posture with bounded evidence/advice refs so humans and agents can consume
observe/advise runs without treating local artifacts as provider state or implying mutation, block,
auto, or rollback support.

#### Scenario: external governance JSON carries Gate A posture

- GIVEN an external governance profile is run through observe or advise mode
- WHEN `di-effect repo governance external-run` emits JSON
- THEN the payload MUST include a Gate A schema version
- AND it MUST preserve run id, plan id, profile id, subject ids, backend refs, evidence refs, and
  advice refs when present
- AND it MUST include runtime support flags that mark mutation, block, auto, and rollback as
  unsupported unless those capabilities are implemented by a post-LTS governed change
- AND it MUST state whether advice production and proof execution actually ran through injected
  adapters

#### Scenario: summary output stays compact and evidence-oriented

- GIVEN a user or agent requests compact output
- WHEN `di-effect repo governance external-run --output summary` completes
- THEN the command MUST emit a bounded summary with schema, status, profile, mode, subjects,
  evidence-ref count, mutation execution state, advice production state, and proof execution state
- AND it MUST reference evidence by path rather than embedding full evidence payloads

#### Scenario: filesystem adapter payloads identify their schema

- GIVEN filesystem runtime adapters write state, advice, proof, evidence, Chronicle-ready event, or
  projection JSON
- WHEN those files are inspected outside the running process
- THEN each file MUST include a schema version for its adapter payload type
- AND that schema version MUST NOT imply provider persistence or mutation support

#### Scenario: filesystem advice payloads expose bounded next-action rows

- GIVEN a filesystem advice adapter writes an advice JSON artifact
- WHEN the artifact is inspected by a human, agent, or external governance caller
- THEN its recommendation rows MUST preserve existing action and confidence fields
- AND each row MUST include bounded evidence-anchored next-action context suitable for handoff
- AND the rows MUST keep provider execution, provider persistence, mutation, rollback, block mode,
  and auto mode unsupported
