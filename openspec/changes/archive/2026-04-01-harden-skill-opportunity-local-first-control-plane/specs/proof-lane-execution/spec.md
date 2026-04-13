# Delta for proof-lane-execution

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Opportunity Sync Full-Chain Verification

Opportunity sync pipelines MUST be validated through a full collect->score->select->sync->verify
cycle that can complete in pure-local mode through `control_plane` without requiring GitLab or
YouTrack readiness.

#### Scenario: auto provider resolves to ready control plane for local-first sync

- GIVEN `sync_skill_evolution_tasks` or `sync_refactor_opportunity_tasks` runs with
  `--work-provider auto`
- AND the local `control_plane` provider is ready
- WHEN provider resolution runs
- THEN the effective provider MUST be `control_plane`
- AND reports MUST record `work_provider_requested=auto`,
  `work_provider_resolution=auto_ready`, and
  `work_provider_resolution_reason=local_first_control_plane`

#### Scenario: explicit hosted provider override remains explicit

- GIVEN an operator passes `--work-provider gitlab` or `--work-provider youtrack`
- WHEN provider resolution runs
- THEN the effective provider MUST stay on the requested provider
- AND the report MUST record `work_provider_resolution=explicit`

### Requirement: Opportunity Learning Bundle Tunes Skill And Refactor Lanes

The proof lane MUST run opportunity learning through one bundled orchestration that tunes both
skill and refactor lanes, verifies fresh discovery and sync artifacts, and summarizes
skip/convergence outcomes before unattended execution is reported.

#### Scenario: unattended bundle uses canary skill sync

- GIVEN `run_opportunity_learning_tune` builds commands for the `unattended` profile
- WHEN it materializes the skill task sync step
- THEN it MUST call `sync_skill_evolution_tasks --apply --apply-mode canary --canary-create-limit 1`
- AND the bundle MUST still run the shared tuning and discovery steps before that sync

#### Scenario: stale discovery or sync reports fail the bundle

- GIVEN the bundle completes a discovery or skill-sync command
- WHEN the corresponding report is missing or older than the freshness window for that command run
- THEN the bundle MUST fail
- AND it MUST report whether the failing artifact was missing or stale

#### Scenario: bundle summary exposes refresh, preview, and skip buckets

- GIVEN a fresh skill sync report is available
- WHEN the bundle emits its terminal summary
- THEN it MUST surface planned actions, refreshed actions, preview actions, and top skip bucket
  summaries
- AND it MUST distinguish capacity, converged, and business skip buckets

#### Scenario: bundle summary surfaces already-open freshness visibility

- GIVEN a fresh skill sync report contains converged `already_open` skips
- WHEN the bundle emits operator-facing sync summaries
- THEN it MUST expose an `open_skips` summary that distinguishes `fresh_open`, `stale_open`, and
  unknown-age already-open skips
- AND the learning/runtime helper that interprets the sync report MUST preserve the same
  breakdown for downstream schedule and operator surfaces

## ADDED Requirements

### Requirement: Opportunity Sync Reuses Existing Open Tasks Safely

Opportunity sync planners MUST converge on existing open tasks by refreshing material contract
drift, skipping unchanged open tasks, and downgrading unsafe mutation requests to dry-run.

#### Scenario: open task drift plans refresh instead of duplicate create

- GIVEN an open task already exists for one opportunity
- AND its material contract fields differ from the current generated task spec
- WHEN the planner evaluates the opportunity
- THEN it MUST plan a `refresh` operation
- AND the planned action MUST record the changed `refresh_fields`

#### Scenario: unchanged open task is classified as converged

- GIVEN an open task already exists and matches the current generated task spec
- WHEN the planner evaluates the opportunity
- THEN it MUST skip duplicate creation with reason `already_open`
- AND downstream skill-opportunity runtime MUST classify that reason as a converged skip rather
  than a learning sample

#### Scenario: preview actions stay neutral in dry-run feedback

- GIVEN opportunity sync runs without effective apply
- WHEN it emits preview actions
- THEN preview action status MUST be `planned`
- AND downstream runtime MUST count those actions as preview-only feedback

#### Scenario: degraded provider state downgrades apply to dry-run

- GIVEN `--apply` was requested for opportunity sync
- AND provider operations are unsupported or state bootstrap returned `state_error_*` metadata
- WHEN the planner materializes execution mode
- THEN it MUST downgrade the run to dry-run
- AND the report MUST preserve the downgrade reason instead of mutating through an unsafe provider
  state
