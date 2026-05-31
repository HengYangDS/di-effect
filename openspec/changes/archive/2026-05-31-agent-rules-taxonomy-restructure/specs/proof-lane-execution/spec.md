# Delta for Proof Lane Execution

---

## MODIFIED Requirements

### Requirement: Collaboration Runtime Paths Select Dedicated Commit Proofs

The repository MUST route collaboration-runtime commit surfaces to dedicated proof leaves that match
their semantics instead of leaving those paths unproved or borrowing unrelated proofs.
Backend-neutral agent workflow proof routing MUST follow the active agent rule taxonomy paths.

#### Scenario: backend-neutral workflow surfaces select backend contract proof

- GIVEN commit-stage universal-gate routing for
  [`skills/README.md`](../../../../../../skills/README.md)
- OR `skills/<skill>/agents/interface.yaml`
- OR [`rules/agents/protocol/coordination.md`][ref-1]
- OR [`AGENTS.md`](../../../../../../AGENTS.md)
- WHEN the plan is compiled
- THEN the plan MUST include `agent-backend-contract`
- AND backend-neutral workflow surfaces MUST NOT rely on handoff or unrelated runtime proofs

[ref-1]: ../../../../../../rules/agents/protocol/coordination.md
