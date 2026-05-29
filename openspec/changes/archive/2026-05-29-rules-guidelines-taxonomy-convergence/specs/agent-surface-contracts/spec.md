# Delta for Agent Surface Contracts

---

## MODIFIED Requirements

### Requirement: Backend-Neutral Root Activation

The repository OpenSpec workflow MUST publish one backend-neutral root activation entrypoint that
directs hosts to official lifecycle surfaces, tracked shared skills, and machine-readable manifests
without requiring a vendor-specific wrapper root as repository truth.

#### Scenario: guidelines split-content taxonomy has one policy owner

- GIVEN live Markdown documents exist under `rules/guidelines/`
- WHEN `di-effect control-plane check guide` evaluates the repository
- THEN every guideline document MUST belong to exactly one of the declared index, decision,
  reference, or metadata categories
- AND category overlap or unclassified guideline documents MUST be reported as guide contract issues
  before merge
- AND guideline bundle source order MUST be derived from the same
  `.config/tooling/repo/agent_guide_contract.toml` taxonomy rather than a Python-only list
