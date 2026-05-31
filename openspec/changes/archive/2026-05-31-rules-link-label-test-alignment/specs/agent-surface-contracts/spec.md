## MODIFIED Requirements

### Requirement: Active Reference Surfaces Use Semantic Link And Guideline Routes

Agent-facing rules and active repository reference documents MUST use semantic Markdown reference
keys and MUST keep guideline route steps bound to the declared taxonomy owner. Guideline reference
pages MUST also keep their reference-only role in the document `Contract`, configured route steps
MUST name at least one load target, and activation routes MUST remain MECE over decision material.

#### Scenario: guide contract default tests cover canonical path labels

- GIVEN `.config/tooling/repo/agent_guide_contract.toml` declares canonical path labels for guide
  authority rows
- WHEN the default guide contract policy loading test evaluates those rows
- THEN the test MUST assert the configured canonical path labels rather than pre-convergence labels
- AND stale path-label expectations MUST fail in Python portability lanes before merge
