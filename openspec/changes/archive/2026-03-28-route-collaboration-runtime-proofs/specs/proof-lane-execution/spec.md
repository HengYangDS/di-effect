# Delta for proof-lane-execution

______________________________________________________________________

## ADDED Requirements

### Requirement: Collaboration Runtime Paths Select Dedicated Commit Proofs

The repository MUST route collaboration-runtime commit surfaces to dedicated proof leaves that match
their semantics instead of leaving those paths unproved or borrowing unrelated proofs.

#### Scenario: backend-neutral workflow surfaces select backend contract proof

- GIVEN commit-stage universal-gate routing for `skills/README.md`
- OR `skills/<skill>/agents/interface.yaml`
- OR `rules/agents/coordination.md`
- OR `AGENTS.md`
- WHEN the plan is compiled
- THEN the plan MUST include `agent-backend-contract`
- AND backend-neutral workflow surfaces MUST NOT rely on handoff or unrelated runtime proofs

#### Scenario: interactive collaboration profile selects execution-boundary proof

- GIVEN commit-stage universal-gate routing for
  `.config/tooling/agents/profiles/interactive.toml`
- OR `.config/tooling/agents/profiles/unattended.toml`
- OR `.config/tooling/agents/git.toml`
- OR `.config/tooling/agents/git.unattended.toml`
- WHEN the plan is compiled
- THEN the plan MUST include `execution-boundary`
- AND those profile paths MUST NOT be left without commit-stage proof routing
