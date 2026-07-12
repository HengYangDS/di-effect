# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agent Context Uses Bounded Capsule Layers

Agent-facing context MUST be generated as bounded capsule layers so token cost stays proportional to
the current subject and proof closure.

#### Scenario: global execution capsule carries bounded extraction evidence refs

- GIVEN governance and capability current-LTS readiness slices have landed
- AND the extraction queue has zero current-LTS actionable slices
- WHEN `di-effect repo autonomy execution-capsule --output json` is emitted
- THEN the payload MUST include a bounded extraction evidence ref with pack count, entry count,
  policy, report ref, and compact pack rows
- AND the summary output MUST expose queued pack count and entry count without embedding the full
  archived extraction evidence history
- AND the queued pack ref MUST NOT claim current-LTS support or mutate the archived extraction
  evidence worktree

#### Scenario: execution capsule keeps deeper next-wave context behind refs

- GIVEN the global execution capsule reports terminal current-LTS extraction corpus posture
- WHEN an agent needs deeper deferred or coordination context
- THEN the capsule MUST expose commands or artifact refs for coordination status, readiness,
  extraction corpus slices, and extraction corpus queued packs
- AND those refs MUST remain machine-readable continuation anchors rather than long prompt text
