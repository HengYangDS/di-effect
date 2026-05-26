## MODIFIED Requirements

### Requirement: Agent Evidence Streams Stay Query-Bounded

Agent-facing evidence and Chronicle consumers MUST treat append-only JSONL files as fact streams,
not as unbounded query documents.

#### Scenario: large JSONL evidence keeps the latest bounded signals visible

- GIVEN a runtime evidence JSONL file grows beyond the generic small-file scan threshold
- WHEN skill evidence mining evaluates approved append-only evidence streams
- THEN it MUST inspect a bounded recent window rather than dropping the file entirely
- AND the opportunity report MUST include compact source details instead of embedding the full log

#### Scenario: remote CI evidence consumes bounded JSONL rows directly

- GIVEN retained remote CI pipeline evidence records JSONL rows under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND the file grows beyond the generic small-file scan threshold
- WHEN `di-effect repo opportunity skill-scan` evaluates that approved stream
- THEN it MUST parse a bounded recent row window through canonical JSONL mapping helpers
- AND it MUST NOT reconstruct the full JSONL stream as a prompt-sized text document before
  classifying the remote CI posture

#### Scenario: bounded queries avoid full stream materialization

- GIVEN an MCP, policy timing, Chronicle runtime, or workflow metrics query needs only recent,
  matching, or aggregate rows
- WHEN the query reads an append-only JSONL stream
- THEN it MUST use a streaming or tail-bounded read path
- AND it MUST NOT require loading the entire stream into memory before filtering

#### Scenario: faster JSON parsing is optional and canonical

- GIVEN the optional `orjson` dependency is installed through the existing stdlib optional
  dependency registry
- WHEN repository JSON/JSONL parsing runs through canonical stdlib JSON helpers
- THEN it MAY use `orjson` for parsing
- AND it MUST preserve the standard-library fallback without introducing a second JSON API surface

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
- AND unresolved stale-created evidence with successful local emulator proof and ready runner
  posture MUST preserve a derived scheduler-assignment classification and recommended recovery
  action as source detail

#### Scenario: successfully recovered stale GitLab scheduler observation stays silent

- GIVEN retained remote CI pipeline evidence records JSONL rows under
  `var/evidence/ci/remote-pipelines.events.jsonl`
- AND the latest parseable remote CI observation records an original stale `created` pipeline
- AND the same observation records a concrete recovery action and `recovered_status=success`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN it MUST NOT emit a live opportunity row for that closed scheduler incident
- AND future recovery analysis MUST rely on the retained fact row or Chronicle evidence rather than
  creating a new skill or backlog row
