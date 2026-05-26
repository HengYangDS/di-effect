## ADDED Requirements

### Requirement: Skill Opportunity Evidence Mining Is Bounded And Taxonomic

Skill opportunity discovery MUST mine bounded runtime evidence into stable opportunity categories
without creating a parallel routing registry.

#### Scenario: skill discovery gap evidence preserves source detail

- GIVEN retained text evidence mentions new skill discovery, skill opportunity discovery, skill
  self-discovery, or equivalent Chinese operating-language phrases
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN it MUST classify the signal as `candidate:meta:evaluate`
- AND the emitted opportunity row MUST preserve the matched discovery signal as source detail
- AND `di-effect repo opportunity skill-sync` MUST preserve that source detail in the projected task
  row

### Requirement: Remote CI Evidence Routes Runtime Residuals To Existing Skill Owners

Remote CI evidence mining MUST route hosted CI scheduler and runtime residuals to the existing CI
runtime parity skill instead of creating new skills or generic backlog rows.

#### Scenario: stale GitLab created scheduler residual preserves assignment facts

- GIVEN retained remote CI pipeline evidence records JSONL rows under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND the latest parseable remote CI observation reports a GitLab pipeline stuck in `created`
- AND the observation includes concrete stuck-age or explicit residual evidence
- AND the observation includes job assignment facts such as `created_job_count`,
  `null_runner_job_count`, `null_queued_duration_job_count`, `tags_missing`, and
  `resource_group_missing`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the emitted opportunity row MUST name `di-effect-ci-runtime-parity-diagnosis` as the owning
  skill
- AND the row MUST preserve the assignment facts, tag/resource-group posture, runner posture,
  emulator proof status, retry action, and recovered status as source detail when present
