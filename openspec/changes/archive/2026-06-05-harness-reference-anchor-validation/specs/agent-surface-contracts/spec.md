# Spec

---

## MODIFIED Requirements

### Requirement: Agent Harness Surface Maps Stay Bounded To Tao Layers

Agent-facing harness analysis MUST expose a bounded surface map that classifies repository harness
surfaces by Tao layer and authority axis, names the canonical repository paths for each surface, and
keeps external harness analogues as reference evidence rather than repository authority. The
machine-readable authority map MUST name normative authority references as authority references, not
as owner fields.

#### Scenario: external harness projection refs resolve markdown anchors

- GIVEN an external harness reference row declares `repo_projection_refs`
- WHEN a projection ref points at a repository Markdown artifact with a `#anchor`
- THEN the agent harness doctor MUST require that anchor to resolve to a heading in that artifact
- AND a projection ref with an anchor MUST NOT point at a non-Markdown artifact
- AND map-field projection refs without repository paths MUST remain valid field-level refs
