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

#### Scenario: skill-scan writes retained history snapshots

- GIVEN `di-effect repo opportunity skill-scan` writes `var/artifacts/skills/opportunities.json` and
  `var/artifacts/skills/opportunities.md`
- WHEN the command runs without `--check`
- THEN it MUST also write one timestamped JSON snapshot under `var/artifacts/skills/history/`
- AND the snapshot payload MUST match the generated skill-opportunity report payload
- AND `di-effect repo opportunity skill-scan --check` MUST NOT create or update history snapshots
