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

#### Scenario: hook timing budget evidence preserves source detail

- GIVEN retained hook timing telemetry records JSONL rows under approved hook timing evidence files
- AND the latest parseable row has top-level `budget_exceeded=true`
- AND that row carries string `budget_violations`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the emitted `evaluate` meta-skill opportunity row MUST preserve those budget violation
  strings as source detail for the hook timing evidence file
- AND `di-effect repo opportunity skill-sync` MUST preserve that source detail in the projected task
  row
