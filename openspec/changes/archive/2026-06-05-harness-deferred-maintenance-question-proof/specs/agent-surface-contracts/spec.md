# Spec

---

## MODIFIED Requirements

### Requirement: Agent Harness Maintenance Posture Stays Machine-Readable

Agent-facing harness maintenance posture MUST keep unresolved design questions, deferred design
questions, and review triggers machine-readable instead of leaving future harness work as prose-only
notes.

#### Scenario: harness map carries governed deferred maintenance questions

- GIVEN a maintenance question is marked `deferred`
- WHEN the agent harness map checker validates the map
- THEN the deferred row MUST carry a non-empty `revisit_trigger`
- AND the deferred row MUST carry repository-local `proof_refs`
- AND each deferred proof ref MUST reference a repository artifact
- AND deferred rows MUST NOT require a decision date
- AND deferred rows MUST NOT reduce residue status counts

#### Scenario: status report projects deferred maintenance-question posture

- GIVEN the harness surface map includes deferred maintenance questions
- WHEN the read-only harness status report is built
- THEN the JSON summary MUST include `deferred_maintenance_question_count`
- AND deferred maintenance question rows MUST project `revisit_trigger`
- AND the human-readable status report MUST include the deferred question count
