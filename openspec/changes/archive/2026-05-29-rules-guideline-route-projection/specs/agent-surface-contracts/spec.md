# Delta for Agent Surface Contracts

---

## MODIFIED Requirements

### Requirement: Backend-Neutral Root Activation

The repository OpenSpec workflow MUST publish one backend-neutral root activation entrypoint that
directs hosts to official lifecycle surfaces, tracked shared skills, and machine-readable manifests
without requiring a vendor-specific wrapper root as repository truth.

#### Scenario: guideline entrypoint route projects from the taxonomy owner

- GIVEN the guideline taxonomy is declared in `.config/tooling/repo/agent_guide_contract.toml`
- WHEN [rules/guidelines.md][guide-guidelines-entrypoint] renders activation route or role taxonomy
  content
- THEN those sections MUST be bounded docs auto-block projections
- AND the projections MUST derive from the configured guideline route-step and role-row metadata
  rather than hand-maintained Markdown tables
- AND docs auto-block validation MUST report drift before merge when the rendered entrypoint no
  longer matches the taxonomy owner

[guide-guidelines-entrypoint]: ../../../../../../rules/guidelines.md
