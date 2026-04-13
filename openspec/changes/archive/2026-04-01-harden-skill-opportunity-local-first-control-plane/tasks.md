# Tasks: Harden skill opportunity local-first control plane

______________________________________________________________________

## Status

- State: archived
- Progress: 13/13 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

- Confirmed the implemented runtime already defaults pure-local work tracking to `control_plane`
  and keeps hosted trackers in adapter roles.
- Wrote the change proposal and design for the local-first control-plane hardening package.
- Added capability deltas for control-plane defaults, provider normalization boundaries,
  opportunity-sync safety, and schedule health surfacing.
- Validated the change package with OpenSpec change validation, completeness, and diff-hygiene
  checks.
- Passed targeted no-coverage pytest validation for schedule maintenance, discovery/runtime,
  learning tune, and skill/refactor sync entrypoints on Windows.
- Passed `python -m scripts.run.run_policy --mode fast --changed-only` after local-first helper
  extraction, compatibility restoration, and OpenSpec delta staging.
- Repaired post-merge refactor sync support parity by restoring shared action/stale-close helpers
  and realigning the work-tracking policy test with the tracked repo policy defaults.

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the implemented runtime now defaults pure-local work tracking to `control_plane`
  instead of GitLab or YouTrack authority.
- [x] 0.2 Map the implemented behavior to `control-plane-coordination`,
  `provider-boundaries`, `proof-lane-execution`, and `schedule-maintenance`.

______________________________________________________________________

## Implementation

- [x] 1.1 Write proposal and design docs for the local-first control-plane hardening package.
- [x] 1.2 Add control-plane delta for local-first master-provider and MCP profile defaults.
- [x] 1.3 Add provider-boundaries delta for tracker description normalization and fail-soft state
  bootstrap.
- [x] 1.4 Add proof-lane delta for auto provider resolution, safe apply downgrade, refresh
  planning, and learning-bundle freshness checks.
- [x] 1.5 Add schedule-maintenance delta for skill-discovery summary, doctor, and metadata
  surfacing.

______________________________________________________________________

## Validation

- [x] 2.1 Run `openspec validate --changes`.
- [x] 2.2 Run `python -m scripts.checks.check_openspec_change_completeness`.
- [x] 2.3 Run `python -m scripts.run.run_policy --mode fast --changed-only`.
- [x] 2.4 Run `git diff --check`.
- [x] 2.5 Repair post-merge refactor sync support parity and rerun the targeted
  `test_work_tracking_policy` / `test_sync_refactor_opportunity_tasks` slices plus the full
  skill-opportunity regression batch.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the local-first opportunity control-plane behavior is accepted
  and merged into live specs.
