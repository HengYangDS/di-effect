# Delta for Agent Surface Contracts

---

## MODIFIED Requirements

### Requirement: Active Reference Surfaces Use Semantic Link And Guideline Routes

Agent-facing rules and active repository reference documents MUST use semantic Markdown reference
keys and MUST keep guideline route steps bound to the declared taxonomy owner. Guideline reference
pages MUST also keep their reference-only role in the document `Contract`, configured route steps
MUST name at least one load target, and activation routes MUST remain MECE over decision material.

#### Scenario: guideline appendix contracts and route steps stay semantically closed

- GIVEN a guideline route step is declared in `.config/tooling/repo/agent_guide_contract.toml`
- WHEN the guide contract policy loads route-step rows
- THEN each route step MUST include at least one normalized path target
- AND empty route-step path lists MUST fail policy loading before rendered guideline routes can
  produce a blank load column
- GIVEN a live reference page under `rules/guidelines/reference/`
- WHEN `di-effect control-plane check guide` evaluates the document contract
- THEN the reference page MUST declare the configured `reference-only` role marker in its `Contract`
  section
- AND a marker outside the `Contract` section MUST NOT satisfy the reference role contract

#### Scenario: guideline physical taxonomy mirrors the taxonomy owner

- GIVEN the guideline taxonomy declares decision, reference, and metadata path categories in
  `.config/tooling/repo/agent_guide_contract.toml`
- WHEN guideline Markdown documents are stored under `rules/guidelines/`
- THEN decision pages MUST live under `rules/guidelines/decision/`
- AND reference pages MUST live under `rules/guidelines/reference/`
- AND metadata authoring pages MUST live under `rules/guidelines/metadata/`
- AND legacy `rules/guidelines/appendices/` paths MUST NOT remain active guideline surfaces
- AND active guideline file names MUST use kebab-case path segments rather than underscore-based
  historical names
