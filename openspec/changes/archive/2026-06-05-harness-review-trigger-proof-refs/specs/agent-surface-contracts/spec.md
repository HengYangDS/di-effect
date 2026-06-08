# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Maintenance Posture Stays Machine-Readable

Agent-facing harness maintenance posture MUST keep unresolved design questions, deferred design
questions, and review triggers machine-readable instead of leaving future harness work as prose-only
notes.

#### Scenario: harness map carries routed review triggers

- GIVEN `docs/_meta/agent_harness_surface_map.json` carries the agent harness surface map
- WHEN `di-effect repo check governance agent-harness` validates maintenance posture
- THEN each review trigger row MUST carry non-empty trigger and required action text
- AND each review trigger row MUST name an owner surface declared by `surface_families`
- AND each review trigger row MUST carry repository-local `proof_refs`
- AND review trigger proof refs MUST obey repository artifact and Markdown-anchor validation
- AND review triggers MUST NOT create runtime state or automatic repository mutation

#### Scenario: status report projects review trigger routing proof

- GIVEN the harness surface map includes valid review triggers
- WHEN `di-effect repo check governance agent-harness-status --json` builds the report
- THEN the JSON report MUST project review trigger owner surfaces and proof refs
- AND the JSON report schema version MUST be `9`
- AND the human-readable status report MUST render review trigger owner surfaces and proof refs
- AND valid maintenance posture MUST NOT change a `closed` residue report into `open_residue`
