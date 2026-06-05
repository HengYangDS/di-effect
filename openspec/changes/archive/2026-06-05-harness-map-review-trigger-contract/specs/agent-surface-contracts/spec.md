# agent-surface-contracts Delta

## ADDED Requirements

### Requirement: Agent Harness Maintenance Posture Stays Machine-Readable

Agent-facing harness maintenance posture MUST keep unresolved design questions and review triggers
inside the machine-readable harness map and derived status report without converting them into
residue or repository authority.

#### Scenario: harness map carries maintenance questions

- GIVEN `docs/_meta/agent_harness_surface_map.json` carries the agent harness surface map
- WHEN `di-effect repo check governance agent-harness` validates maintenance posture
- THEN the map MUST include required `maintenance_questions` rows
- AND each maintenance question row MUST carry non-empty question, status, decision surface, and
  rationale text
- AND the analysis dossier MUST retain matching `Open Questions` and `Review Triggers` sections
- AND maintenance questions MUST NOT change the residue status counts

#### Scenario: harness map carries review triggers

- GIVEN `docs/_meta/agent_harness_surface_map.json` carries the agent harness surface map
- WHEN `di-effect repo check governance agent-harness` validates maintenance posture
- THEN the map MUST include required `review_triggers` rows
- AND each review trigger row MUST carry non-empty trigger and required action text
- AND review triggers MUST NOT create runtime state or automatic repository mutation

#### Scenario: status report projects maintenance posture

- GIVEN the harness surface map includes valid maintenance questions and review triggers
- WHEN `di-effect repo check governance agent-harness-status --json` builds the report
- THEN the JSON report MUST include maintenance question and review trigger counts
- AND it MUST project maintenance question and review trigger rows
- AND valid maintenance posture MUST NOT change a `closed` residue report into `open_residue`
