## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill interface
sidecar metadata drift, governed skill proof suite drift and lifecycle coverage, external skill
provenance gaps, deterministic skill proof report status, portfolio proof coverage posture, proof
posture, and activation-contract-derived relation proof coverage while preserving tracked skill
structure, activation coverage, and proof ledgers as the SSOT, separating structural drift from
coverage-gap candidates, and excluding generated policy governance-fact artifacts from evidence
inputs.

#### Scenario: skill-sync projects evidence owner and source context

- GIVEN `di-effect repo opportunity skill-scan` emits an evidence-backed meta-skill opportunity row
- WHEN `di-effect repo opportunity skill-sync` projects local task rows
- THEN the projected task MUST name `di-effect-skill-portfolio-governance` as `owner_skill`
- AND the projected task MUST preserve source opportunity id, severity, evidence, category,
  source-count, and source paths when present
- AND the projected task MUST preserve the meta-skill kind when present
- AND the projected task MUST include a conservative recommended action that evaluates existing
  skill portfolio proof, scanner, and evolution mechanics before creating, splitting, or renaming
  skills
