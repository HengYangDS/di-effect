## MODIFIED Requirements

### Requirement: Skill Opportunity Discovery Mines Concrete Evidence

Skill-opportunity discovery MUST mine bounded retained execution evidence for explicit unknown skill
intent, repeated activation coverage gaps, second-order meta-skill signals, governed skill interface
sidecar metadata drift, governed skill proof suite drift and lifecycle coverage, external skill
provenance gaps, deterministic skill proof report status, portfolio proof coverage posture, proof
posture, activation-contract-derived relation proof coverage, and existing-skill residuals from
approved structured evidence while preserving tracked skill structure, activation coverage, and
proof ledgers as the SSOT, separating structural drift from coverage-gap candidates, and excluding
generated policy governance-fact artifacts from evidence inputs.

#### Scenario: remote CI scheduler residual routes to existing skill owner

- GIVEN retained remote CI pipeline evidence records JSONL rows under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND the last parseable remote CI observation in file order reports a scheduler residual, manual
  retry requirement, retry requirement, or stuck remote `created` state
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the emitted opportunity row MUST name `di-effect-ci-runtime-parity-diagnosis` as the owning
  skill
- AND the row MUST preserve provider, pipeline or run id, ref, status, retry posture, and recovery
  action as source detail when present
- AND `di-effect repo opportunity skill-sync` MUST preserve that source detail in the projected task
  row

#### Scenario: closed remote CI scheduler residual stays silent

- GIVEN retained remote CI pipeline evidence records JSONL rows under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND the last parseable remote CI observation in file order no longer reports a scheduler residual,
  manual retry requirement, retry requirement, or stuck remote `created` state
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN it MUST NOT emit a live opportunity row for older remote CI scheduler residual rows in the
  same evidence file
