# Schedule Maintenance Specification

---

## Purpose

Runtime schedule semantics and maintenance operations.

---

## Requirements

### Requirement: Temporal Schedule Identity Uses Canonical Tokens

Temporal schedule maintenance MUST use canonical registry job tokens, canonical invocation triggers,
and the `job_name` workflow-name template without preserving alternate input spellings or removed
template sentinels.

#### Scenario: schedule workflow names render through job_name only

- GIVEN a Temporal schedule uses the managed-job registry
- WHEN workflow names are resolved from a template
- THEN the template MUST interpolate the canonical kebab-case `job_name`
- AND removed alternate placeholders or fixed sentinel templates MUST NOT resolve to alternate
  workflow names

#### Scenario: invocation triggers use canonical tokens

- GIVEN a Temporal schedule or runtime fact records an invocation trigger
- WHEN the trigger context is built
- THEN only `event`, `periodic`, or `manual` are valid trigger tokens
- AND schedule, CLI, or human aliases MUST NOT be treated as canonical trigger input

### Requirement: Temporal Schedule Catchup Window Zero Disables Backfill

Temporal schedule maintenance MUST treat non-positive catchup-window values as an explicit request
to disable backfill.

#### Scenario: Zero catchup window disables backfill

- GIVEN a schedule configuration with `catchup_window_seconds=0`
- WHEN [`di-effect repo temporal schedules`][implementation-temporal-schedules] resolves the catchup
  window
- THEN it MUST map the value to disabled backfill semantics
- AND the command MUST avoid creating an effective positive backfill window

#### Scenario: Positive catchup window still backfills

- GIVEN a schedule configuration with a positive catchup window
- WHEN the resolver runs
- THEN the positive value MUST remain in effect
- AND existing overlap or trigger behavior MUST remain unchanged

### Requirement: Schedule Surfaces Expose Skill Discovery Health

Temporal schedule maintenance MUST surface current skill-discovery artifact health in CLI summaries,
doctor output, and eligible job metadata.

#### Scenario: schedule summary includes skill-discovery status

- GIVEN `di-effect repo temporal schedules` builds its payload from the latest skill-discovery
  artifact
- WHEN it emits the terminal summary for a schedule action
- THEN the summary MUST include `skill_discovery=<status>/<inputs_status>`
- AND payload summary MUST preserve both `skill_discovery_status` and
  `skill_discovery_inputs_status`

#### Scenario: doctor escalates missing or blocking degraded inputs only

- GIVEN schedule doctor evaluates skill-discovery health
- WHEN the discovery report is missing
- THEN it MUST emit `skill_discovery_report_missing`
- AND WHEN inputs are degraded because blocking sources failed
- THEN it MUST emit `skill_discovery_inputs_degraded`
- BUT warning-only discovery inputs MUST remain non-blocking for doctor health

#### Scenario: eligible Temporal job metadata carries skill-discovery fields

- GIVEN schedule specs are materialized for `single-agent-cycle`, `opportunity-discovery`, or
  `learning-tune`
- WHEN job metadata is prepared for Temporal UI summaries and details
- THEN metadata MUST include `skill_discovery_status` and `skill_discovery_inputs_status`
- AND it MAY include degraded or warning input lists when present

#### Scenario: unrelated maintenance jobs do not inherit discovery metadata

- GIVEN schedule specs are materialized for jobs outside the opportunity-discovery surfaces
- WHEN job metadata is prepared
- THEN those jobs MUST NOT inherit skill-discovery metadata solely because the artifact exists

### Requirement: Schedule Surfaces Expose Skill Sync Health

Temporal schedule maintenance MUST surface current skill-sync artifact health in CLI summaries,
doctor output, and eligible learning-tune job metadata without making hosted trackers authoritative.

#### Scenario: schedule summary includes skill-sync freshness

- GIVEN `di-effect repo temporal schedules` builds its payload from the latest skill-sync artifact
- WHEN it emits the terminal summary for a schedule action
- THEN the summary MUST include `skill_sync=<report_status>/<open_skips>`
- AND payload summary MUST preserve `skill_sync_status`, `skill_sync_age_minutes`,
  `skill_sync_open_skips`, and `skill_sync_top_skip`

#### Scenario: doctor reports unknown open-skip classifications as warnings only

- GIVEN schedule doctor evaluates skill-sync health
- WHEN the sync report records a non-zero `unknown_open_skip_count`
- THEN it MUST preserve `skill_sync_unknown_open_skips_present` as a warning signal
- AND the warning MUST NOT make schedule doctor unhealthy by itself
- BUT a missing sync report MUST remain non-blocking for doctor health

#### Scenario: only learning-tune metadata carries skill-sync snapshot

- GIVEN schedule specs are materialized for managed jobs
- WHEN job metadata is prepared for `learning-tune`
- THEN metadata MUST include the eligible `skill_sync_*` fields from the latest snapshot
- AND other jobs MUST NOT inherit `skill_sync_status` solely because the artifact exists

[implementation-temporal-schedules]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/__main__.py
