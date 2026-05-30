# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Remote CI Evidence Routes Runtime Residuals To Existing Skill Owners

Remote CI evidence mining MUST route hosted CI scheduler and runtime residuals to the existing CI
runtime parity skill instead of creating new skills or generic backlog rows.

#### Scenario: GitLab multi-ref evidence capture preserves batch temporal order

- GIVEN `di-effect ci evidence gitlab-pipelines` captures GitLab pipelines from multiple list
  endpoints in one invocation, such as `--ref dev --ref master`
- AND the provider returns a bounded page of pipelines for each requested ref
- WHEN the command appends `remote_ci_pipeline_observation` and optional `remote_ci_job_observation`
  rows to `var/evidence/ci/remote-pipelines.events.jsonl`
- THEN it MUST append all collected pipeline observation blocks from older provider creation time to
  newer provider creation time across the whole command invocation
- AND each pipeline block MUST keep the pipeline row before that pipeline's job rows
- AND retried job observations within a pipeline MUST still append the failed job before the
  subsequent successful retry job
- AND the command MUST remain read-only against the hosted provider
