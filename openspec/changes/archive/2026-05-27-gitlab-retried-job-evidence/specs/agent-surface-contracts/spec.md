## MODIFIED Requirements

### Requirement: Remote CI Evidence Routes Runtime Residuals To Existing Skill Owners

Remote CI evidence mining MUST route hosted CI scheduler and runtime residuals to the existing CI
runtime parity skill instead of creating new skills or generic backlog rows.

#### Scenario: retried GitLab failed jobs remain evidence-visible

- GIVEN a GitLab pipeline job fails with a dependency-fetch trace
- AND the job is retried successfully before evidence capture runs
- WHEN `di-effect ci evidence gitlab-pipelines --include-failed-job-traces` captures that pipeline
- THEN the GitLab jobs request MUST include retried jobs
- AND the failed job observation MUST preserve the bounded failure pattern and trace excerpt
- AND the successful retry job observation MUST be appended after the failed job observation
- AND `di-effect repo opportunity skill-scan` MUST be able to treat the subsequent successful retry
  row as closure evidence for the same pipeline runtime residual
