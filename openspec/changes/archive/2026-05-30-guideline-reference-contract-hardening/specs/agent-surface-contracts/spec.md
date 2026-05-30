# Agent Surface Contracts Delta

## MODIFIED Requirements

### Requirement: Active Reference Surfaces Use Semantic Link And Guideline Routes

Agent-facing rules and active repository reference documents MUST use semantic Markdown reference
keys and MUST keep guideline route steps bound to the declared taxonomy owner. Guideline reference
appendices MUST also keep their reference-only role in the document `Contract`, and configured route
steps MUST name at least one load target.

#### Scenario: guideline appendix contracts and route steps stay semantically closed

- GIVEN a guideline route step is declared in `.config/tooling/repo/agent_guide_contract.toml`
- WHEN the guide contract policy loads route-step rows
- THEN each route step MUST include at least one normalized path target
- AND empty route-step path lists MUST fail policy loading before rendered guideline routes can
  produce a blank load column
- GIVEN a live reference appendix under `rules/guidelines/appendices/`
- WHEN `di-effect control-plane check guide` evaluates the document contract
- THEN the appendix MUST declare the configured `reference-only` role marker in its `Contract`
  section
- AND a marker outside the `Contract` section MUST NOT satisfy the appendix role contract
