# Delta for agent-surface-contracts

---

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

#### Scenario: GitLab job trace capture records dependency residual evidence

- GIVEN a hosted GitLab pipeline has a failed job whose trace contains a bounded dependency-fetch
  failure pattern such as pip `IncompleteRead`
- WHEN `di-effect ci evidence gitlab-pipelines --include-jobs --include-failed-job-traces` captures
  that pipeline
- THEN the command MUST append a `remote_ci_job_observation` row under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND the row MUST include provider, pipeline id, job id/name, ref, SHA, status, failure category,
  dependency source, failure pattern, retry posture, recovery action, and compact log excerpt when
  those facts are available
- AND `di-effect repo opportunity skill-scan` MUST route the unresolved job residual to
  `di-effect-ci-runtime-parity-diagnosis`
- AND the capture command MUST NOT cancel, retry, create, or otherwise mutate remote pipelines or
  jobs
