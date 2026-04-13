# Delta for quality

______________________________________________________________________

## ADDED Requirements

### Requirement: Live Workflow Guidance Stays Backend-Neutral

Tracked current-truth workflow guidance MUST not depend on vendor-specific OpenSpec bridge
roots or vendor-specific initialization commands.

#### Scenario: Live workflow docs reintroduce a vendor root

- GIVEN a tracked live workflow surface under `skills/`, `openspec/`, `docs/guides/`, or
  `README.md`
- WHEN a maintainer adds `.codex/`, another backend-named root, or any other vendor root as a canonical
  workflow dependency
- THEN the backend-neutrality check MUST fail
- AND the violation MUST identify the file and marker

#### Scenario: Historical archives remain readable

- GIVEN archived changes or research notes contain older backend-specific references
- WHEN the neutrality check runs
- THEN those historical surfaces MUST remain outside the enforced live-guidance scope
- AND the check still protects current-truth workflow documents
