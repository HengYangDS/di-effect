## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill interface
sidecar metadata drift, governed skill proof suite drift and lifecycle coverage, external skill
provenance gaps, deterministic skill proof report status, portfolio proof coverage posture, proof
projection freshness posture, activation-contract-derived relation proof coverage, and
existing-skill residuals from approved structured evidence while preserving tracked skill structure,
activation coverage, and proof ledgers as the SSOT, separating structural drift from coverage-gap
candidates, and excluding generated policy governance-fact artifacts from evidence inputs.

#### Scenario: stale skill proof projection becomes a portfolio opportunity

- GIVEN local `var/artifacts/skills/proof_report.json` or `var/artifacts/skills/proof_report.md`
  exists
- AND the existing projection no longer matches the current computed skill proof report
- WHEN `di-effect repo opportunity skill-scan` builds the skill opportunity report
- THEN it MUST emit an `evidence_existing_skill` row for `di-effect-skill-portfolio-governance` with
  issue `stale_skill_proof_projection`
- AND the row MUST preserve the stale projection path or paths
- AND the row MUST name `di-effect repo opportunity skill-proof` as the repair command
- AND missing ignored local proof projection files MUST NOT emit a freshness opportunity
