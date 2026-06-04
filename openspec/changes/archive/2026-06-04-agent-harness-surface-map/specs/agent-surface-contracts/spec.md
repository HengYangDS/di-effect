# Delta for agent-surface-contracts

---

## ADDED Requirements

### Requirement: Agent Harness Surface Maps Stay Bounded To Tao Layers

Agent-facing harness analysis MUST expose a bounded surface map that classifies repository harness
surfaces by Tao layer, authority axis, canonical paths, owned responsibility, and excluded
responsibility.

#### Scenario: harness map covers the full surface family

- GIVEN an agent or maintainer evaluates repository agent harness scope
- WHEN the harness surface map is inspected
- THEN it MUST cover Tao, agent entrypoints, active directives, OpenSpec, tracked skills, MCP,
  control-plane runtime, task worktrees, proof lanes, Chronicle, machine manifests, and completion
  claim projections
- AND it MUST classify each covered surface by Tao layer
- AND it MUST state what each surface must not own

#### Scenario: external harness references remain evidence

- GIVEN the harness map cites external projects or protocols such as OpenSpec upstream, Spec Kit,
  Superpowers, or MCP
- WHEN those references are used in repository analysis
- THEN they MUST remain evidence or comparison models
- AND they MUST NOT become repository authority without a separate governed transition

#### Scenario: long-context harness conclusions expose coverage and residue

- GIVEN an agent or maintainer synthesizes a broad or long-running agent-harness discussion
- WHEN the conclusion is projected into tracked repository artifacts
- THEN it MUST identify the source corpus or mapped surface families used for the conclusion
- AND it MUST distinguish accepted design, rejected authority models, and future candidate changes
- AND it MUST NOT present a local projection, prompt pattern, workflow phase, or tool adapter as
  full harness coverage without naming the remaining mapped residue

#### Scenario: local harness implementation does not imply full coverage

- GIVEN a local implementation improves one agent-facing harness projection
- WHEN closeout or analysis claims harness coverage
- THEN the claim MUST distinguish the improved local projection from the wider harness surface map
- AND it MUST NOT imply full harness coverage unless the mapped surface families have been
  explicitly evaluated or excluded
