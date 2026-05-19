# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agent Context Uses Bounded Capsule Layers

Agent-facing context MUST be generated as bounded capsule layers so token cost stays proportional to
the current subject and proof closure.

#### Scenario: global execution capsule carries deferred design-prep packs

- GIVEN governance and capability current-LTS readiness slices have landed
- AND the design-prep queue has zero current-LTS actionable slices
- WHEN `di-effect repo autonomy execution-capsule --output json` is emitted
- THEN the payload MUST include a bounded `design_prep_deferred_packs` ref with pack count, entry
  count, policy, report ref, and compact pack rows
- AND the summary output MUST expose deferred pack count and entry count without embedding the full
  retained design-prep history
- AND the deferred pack ref MUST NOT claim current-LTS support or mutate the retained design-prep
  worktree

#### Scenario: execution capsule keeps deeper next-wave context behind refs

- GIVEN the global execution capsule reports terminal current-LTS design-prep posture
- WHEN an agent needs deeper deferred or coordination context
- THEN the capsule MUST expose commands or artifact refs for coordination status, readiness,
  design-prep slices, and design-prep deferred packs
- AND those refs MUST remain machine-readable continuation anchors rather than long prompt text
