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

- GIVEN retained hook timing telemetry records approved pre-commit or pre-push JSONL events
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the report MUST include a `meta_skill_evidence` row with category `evidence_meta_skill` only
  when the latest parseable hook timing event in that file has top-level `budget_exceeded=true`
- AND the row MUST classify the signal as the bounded `evaluate` meta-skill family
- AND earlier budget overruns followed by a subsequent in-budget hook timing event MUST NOT emit a
  current skill opportunity row

#### Scenario: hook timing evidence uses structured budget-overrun fields

- GIVEN retained hook timing telemetry records JSONL rows under approved hook timing evidence files
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN it MUST classify hook timing budget evidence from the latest parseable row's top-level
  `budget_exceeded` boolean field
- AND rows without top-level `budget_exceeded=true` MUST NOT emit hook timing skill opportunity rows
- AND nested diagnostic fields or textual tokens inside hook timing files MUST NOT trigger hook
  timing skill opportunity rows
