# Agent Surface Contracts Delta

## MODIFIED Requirements

### Requirement: Active Reference Surfaces Use Semantic Link And Guideline Routes

Agent-facing rules and active repository reference documents MUST use semantic Markdown reference
keys and MUST keep guideline route steps bound to the declared taxonomy owner. Guideline reference
appendices MUST also keep their reference-only role in the document `Contract`, configured route
steps MUST name at least one load target, and activation routes MUST remain MECE over decision
material.

#### Scenario: guideline activation route stays MECE over decision material

- GIVEN guideline route steps and decision paths are declared in
  `.config/tooling/repo/agent_guide_contract.toml`
- WHEN `di-effect control-plane check guide` evaluates guideline taxonomy
- THEN each route step name MUST be unique
- AND each route target path MUST appear in at most one route step
- AND every configured decision path MUST appear in exactly one route step
- AND reference paths MAY appear as optional lookup targets only when they remain unique and
  taxonomy-owned
