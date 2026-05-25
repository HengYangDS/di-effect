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

#### Scenario: hook timing budget overruns become evaluate evidence

- GIVEN retained hook timing telemetry records a pre-commit or pre-push event with
  `budget_exceeded=true`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the report MUST include a `meta_skill_evidence` row with category `evidence_meta_skill`
- AND the row MUST classify the signal as the bounded `evaluate` meta-skill family
- AND hook timing events without budget overruns MUST NOT emit skill opportunity rows
