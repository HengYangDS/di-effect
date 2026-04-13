# Design: Harden skill opportunity local-first control plane

______________________________________________________________________

## Decision

Promote the already-implemented local-first behavior into the existing
`control-plane-coordination`, `provider-boundaries`, `proof-lane-execution`, and
`schedule-maintenance` capabilities instead of inventing a parallel opportunity-sync capability.

______________________________________________________________________

## Rationale

The runtime and tests already moved. The remaining gap is governance.

Without a spec update, future work can easily reintroduce hosted-tracker assumptions because the
live capability language still implies that GitLab/YouTrack may be the ordinary source of truth
for opportunity sync and unattended schedule flows.

The new behavior has two distinct contracts that both need to stay stable:

1. pure-local control-plane execution must work without hosted credentials
1. hosted adapters must remain usable without becoming implicit lifecycle authority

Those contracts touch four capability boundaries, so the correct fix is a coordinated delta across
those existing capabilities rather than a new isolated surface.

______________________________________________________________________

## Design Choices

### Keep One Local Master And One Default MCP Profile

- `control_plane` remains both the default provider and the `single_master`
- `youtrack` and `gitlab` stay adapter-only unless tracked policy is deliberately changed
- the default MCP profile becomes `agentic-memory`, and `control_plane` resolves to that same
  profile so local execution does not route through hosted-team defaults

### Normalize Tracker Descriptions Into The Shared Task Contract

- GitLab and YouTrack state projection parse the generated markdown sections `Goal`, `Acceptance`,
  `Metadata`, and `Files`
- the shared fields exposed to planners are `goal`, `acceptance`, `risk_budget`, `commit_type`,
  `responsible_agent_id`, and `files`
- `scope` and `priority` still prefer native labels or tags when available but may fall back to
  description metadata
- adapter-native ids remain supplemental metadata outside the neutral task contract

### Fail Soft On Adapter Bootstrap, Fail Closed On Mutating Apply

- hosted adapter state loading returns an empty task map plus `state_error_*` metadata when
  bootstrap or client initialization fails
- planning may continue with empty state so discovery and preview flows stay local-first
- mutating `--apply` requests downgrade to dry-run whenever provider operations are unsupported or
  the state bootstrap is degraded

### Converge Existing Open Tasks Instead Of Re-Creating Them

- auto provider resolution checks `control_plane` first and records `resolution=auto_ready` with
  `resolution_reason=local_first_control_plane` when that path is ready
- explicit `--work-provider gitlab|youtrack|control_plane` remains explicit
- sync planners compare material contract fields on open tasks; material drift becomes `refresh`,
  unchanged open tasks become `already_open`
- downstream learning treats `already_open` as converged and `planned` as preview-only feedback so
  the model does not learn from non-actions as if they were successful mutations

### Surface Skill Discovery Health Across Unattended Operations

- `run_opportunity_learning_tune` becomes the shared learning bundle for unattended tune surfaces,
  verifies fresh discovery and sync reports, and summarizes preview, refresh, and skip buckets
- missing or stale reports fail the bundle; warning-only discovery inputs remain visible but
  non-fatal when freshness is intact
- `manage_temporal_schedules` and Temporal static summary/details propagate
  `skill_discovery_status` and `skill_discovery_inputs_status` for eligible jobs only
- doctor output escalates missing reports and blocking degraded inputs, while advisory warning
  inputs stay visible in metadata without failing health on their own

______________________________________________________________________

## Validation Plan

- run `openspec validate --changes`
- run `python -m scripts.checks.check_openspec_change_completeness`
- run `python -m scripts.run.run_policy --mode fast --changed-only`
- run `git diff --check`
