# Spec

---

## MODIFIED Requirements

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: status report artifact posture stays on-demand

- GIVEN the harness status report is derived from the machine-readable harness surface map and
  repository path facts
- WHEN the repository records the status-report artifact posture decision
- THEN the status report MUST remain an on-demand read-only command projection
- AND the decision MUST NOT promote the generated report to a tracked DocOS artifact
- AND tracked artifact promotion MUST require a separate OpenSpec change with source ownership and
  freshness proof

### Requirement: Agent Harness Maintenance Posture Stays Machine-Readable

Agent-facing harness maintenance posture MUST keep unresolved design questions, deferred design
questions, and review triggers machine-readable instead of leaving future harness work as prose-only
notes.

#### Scenario: status report projects maintenance-question queue posture

- GIVEN the harness surface map includes valid maintenance questions and review triggers
- WHEN `di-effect repo check governance agent-harness-status --json` builds the report
- THEN the JSON report MUST include maintenance question, unresolved maintenance question, decided
  maintenance question, deferred maintenance question, and review trigger counts
- AND it MUST project maintenance question owner surface, opened date, and review cadence fields
- AND it MUST project decision date and proof refs for decided maintenance questions
- AND it MUST project maintenance question and review trigger rows
- AND the human-readable status report MUST include the unresolved question count
- AND the human-readable status report MUST include the decided question count
- AND the human-readable status report MUST include the deferred question count
- AND valid maintenance posture MUST NOT change a `closed` residue report into `open_residue`
