# Delta for Agent Surface Contracts

---

## ADDED Requirements

### Requirement: Agent Session Output Is State-Sensitive

Agent-facing output rules MUST converge by task state: proven closeout summarizes evidence and
residual risk without manufacturing open-ended next steps, while blocked, planning, or residual work
keeps next steps bounded to real remaining actions.

#### Scenario: completed closeout does not manufacture a roadmap

- GIVEN an agent has completed implementation, validation, archive closeout, publication, and
  required remote observation for the requested batch
- AND no blocker or residual follow-up is required for that batch
- WHEN the agent renders the user-facing closeout response
- THEN the response MUST summarize completed work, key decisions, evidence, and residual risks or
  blockers
- AND it MUST NOT include a comprehensive Next Steps roadmap solely because a generic output rule
  requires one
- AND it MAY state that no residual next action remains for the completed batch

#### Scenario: residual or planning output keeps next steps bounded

- GIVEN the user asks for planning guidance or the current batch still has blocked, deferred, or
  release/operations follow-up work
- WHEN the agent renders Next Steps
- THEN those steps MUST be tied to concrete residual work, blockers, verification, release, or
  operations follow-up
- AND the agent MUST NOT expand a completed narrow batch into an unrelated repo-wide roadmap

#### Scenario: machine workflow artifacts remain actionable

- GIVEN a generated workflow, handoff, or proof artifact has a schema field named `next_steps`
- WHEN the artifact is validated as machine-readable evidence
- THEN that artifact MAY still require non-empty actionable next-step rows
- AND that artifact requirement MUST NOT force every user-facing closeout response to include a
  comprehensive roadmap after proven completion
