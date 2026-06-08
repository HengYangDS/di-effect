# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Maintenance Posture Stays Machine-Readable

Agent-facing harness maintenance posture MUST keep unresolved design questions, deferred design
questions, and review triggers machine-readable instead of leaving future harness work as prose-only
notes.

#### Scenario: changed harness surfaces require review trigger handling evidence

- GIVEN changed-scope governance includes paths that match
  `docs/_meta/agent_harness_surface_map.json` `surface_families[*].canonical_paths`
- WHEN `di-effect repo check governance agent-harness-trigger-applicability` validates the changed
  scope
- THEN the check MUST fail unless the changed scope includes review-trigger handling evidence
- AND updating `docs/_meta/agent_harness_surface_map.json` MUST count as handling evidence
- AND archived OpenSpec rationale under `openspec/changes/archive/` MUST count as handling evidence
- AND `var/**` runtime paths MUST NOT create a trigger-applicability requirement
- AND the check MUST NOT mutate repository state or create a second lifecycle authority
