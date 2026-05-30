# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Remote CI Evidence Routes Runtime Residuals To Existing Skill Owners

Remote CI evidence mining MUST route hosted CI scheduler and runtime residuals to the existing CI
runtime parity skill instead of creating new skills or generic backlog rows.

#### Scenario: GitLab ref-list evidence capture preserves temporal append order

- GIVEN `di-effect ci evidence gitlab-pipelines` captures GitLab pipelines from a list endpoint such
  as `--ref dev` or `--ref master`
- AND the provider returns multiple pipelines in newest-first order
- WHEN the command appends `remote_ci_pipeline_observation` and optional `remote_ci_job_observation`
  rows to `var/evidence/ci/remote-pipelines.events.jsonl`
- THEN it MUST append older pipeline observation blocks before newer pipeline observation blocks
- AND each pipeline block MUST keep the pipeline row before that pipeline's job rows
- AND retried job observations within a pipeline MUST still append the failed job before the
  subsequent successful retry job
- AND the command MUST remain read-only against the hosted provider
