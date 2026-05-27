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

#### Scenario: hook timing skipped stages do not close stage residuals

- GIVEN retained hook timing telemetry records a top-level budget overrun for a specific stage such
  as `policy_full`
- AND a subsequent parseable hook timing row has top-level `budget_exceeded=false`
- AND that subsequent row reports `stage_seconds.policy_full=0.0` because the stage did not run
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the earlier `policy_full` timing residual MUST remain live
- AND the emitted opportunity row MUST remain owned by `di-effect-quality-gate-triage`
- AND a subsequent non-overrun row MAY close that residual only when it carries positive timing
  evidence for the violated stage
