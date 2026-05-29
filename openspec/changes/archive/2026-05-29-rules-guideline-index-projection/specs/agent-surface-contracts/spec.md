# Delta for Agent Surface Contracts

---

## MODIFIED Requirements

### Requirement: Backend-Neutral Root Activation

The repository OpenSpec workflow MUST publish one backend-neutral root activation entrypoint that
directs hosts to official lifecycle surfaces, tracked shared skills, and machine-readable manifests
without requiring a vendor-specific wrapper root as repository truth.

#### Scenario: guideline indexes project from the taxonomy owner

- GIVEN the guideline taxonomy is declared in `.config/tooling/repo/agent_guide_contract.toml`
- WHEN [rules/guidelines/README.md][guide-guidelines-index] or
  [rules/guidelines/appendices/README.md][guide-guidelines-appendices-index] lists guideline
  documents
- THEN those lists MUST be bounded docs auto-block projections
- AND the projections MUST derive from the configured guideline decision, metadata, and reference
  paths rather than hand-maintained Markdown lists
- AND docs auto-block validation MUST report drift before merge when the rendered indexes no longer
  match the taxonomy owner

[guide-guidelines-appendices-index]: ../../../../../../rules/guidelines/appendices/README.md
[guide-guidelines-index]: ../../../../../../rules/guidelines/README.md
