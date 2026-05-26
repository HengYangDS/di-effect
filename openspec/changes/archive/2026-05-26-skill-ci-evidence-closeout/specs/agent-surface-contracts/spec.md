# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Remote CI Evidence Routes Runtime Residuals To Existing Skill Owners

Remote CI evidence mining MUST route hosted CI scheduler and runtime residuals to the existing CI
runtime parity skill instead of creating new skills or generic backlog rows.

#### Scenario: GitLab pipeline status capture closes stale scheduler residuals

- GIVEN retained remote CI pipeline evidence records a stale GitLab `created` scheduler residual
- WHEN `di-effect ci evidence gitlab-pipelines` captures a subsequent GitLab pipeline observation
  whose status is `success`
- THEN the command MUST append a `remote_ci_pipeline_observation` row under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND `di-effect repo opportunity skill-scan` MUST treat that subsequent clean observation as
  closure evidence rather than continuing to emit a live scheduler residual opportunity
- AND the capture command MUST NOT cancel, retry, create, or otherwise mutate remote pipelines
