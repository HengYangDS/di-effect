# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill interface
sidecar metadata drift, governed skill proof suite drift and lifecycle coverage, external skill
provenance gaps, deterministic skill proof report status, portfolio proof coverage posture, proof
coverage task projection, activation-contract health, and activation-contract-derived coverage
matrix posture while preserving tracked skill activation contracts as the coverage authority and
excluding runtime artifact paths from coverage-gap candidates.

#### Scenario: skill-scan exposes activation-contract coverage matrix

- GIVEN `.config/tooling/repo/skill_activation_contracts.toml` declares tracked skills and required
  repository scope
- WHEN `di-effect repo opportunity skill-scan` builds its JSON report
- THEN the report MUST include a `coverage_matrix` object
- AND the matrix MUST include summary counts, per-skill subject/authority/operation rows, and
  required-scope rows
- AND required-scope coverage MUST be derived from the canonical activation matching logic or
  activation-contract path-glob rows rather than a parallel registry

#### Scenario: skill-scan Markdown renders coverage posture

- GIVEN `di-effect repo opportunity skill-scan` builds its Markdown report
- WHEN the report includes a `coverage_matrix` object
- THEN the Markdown MUST render `Coverage Matrix` and `Required Scope` sections
- AND those sections MUST be rendered from the JSON matrix payload rather than a separate
  Markdown-only computation
