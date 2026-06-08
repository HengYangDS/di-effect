## ADDED Requirements

### Requirement: Ruff rule posture is inventoried

Quality-tooling inventory proof MUST expose the Ruff rule posture used by repository Python lint
gates so selector coverage, preview enablement, formatter coupling, and per-file ignore growth are
reviewable from generated artifacts.

#### Scenario: quality inventory renders Ruff selector posture

- GIVEN Ruff is the repository Python style-lint authority
- WHEN quality-tooling inventory generation or check builds its lint config inventory
- THEN the inventory MUST record Ruff `select`, `extend-select`, strict-profile `extend-select`,
  ignored selectors, preview enablement, formatter quote coupling, and per-file ignore entries
- AND the generated Markdown artifact MUST render Ruff rule posture, selector sets, formatter
  coupling, and per-file ignore tables
