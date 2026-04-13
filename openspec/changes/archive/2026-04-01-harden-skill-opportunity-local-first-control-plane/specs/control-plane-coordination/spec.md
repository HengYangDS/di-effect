# Delta for control-plane-coordination

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Single-Master Provider

The work-tracking control plane MUST enforce exactly one master provider at any time, and the
repo-local default/master pair MUST preserve pure-local execution by defaulting both values to
`control_plane`.

#### Scenario: local-first policy resolves control plane as the default master

- GIVEN the tracked repo work-tracking policy
- WHEN default-provider and single-master checks evaluate ordinary local execution
- THEN `provider` MUST resolve to `control_plane`
- AND `single_master` MUST resolve to `control_plane`
- AND the default path MUST NOT require GitLab or YouTrack readiness

#### Scenario: hosted trackers remain adapter-only unless policy changes

- GIVEN `youtrack` and `gitlab` are listed as adapter-only providers in the tracked policy
- WHEN those providers participate in sync or view operations
- THEN they MAY act as projection or operation adapters
- AND they MUST NOT become lifecycle authority unless the tracked policy is deliberately changed

## ADDED Requirements

### Requirement: Local-First MCP Profiles Follow The Master Provider

Work-tracking defaults MUST align the default MCP profile with the local-first master provider so
ordinary local execution resolves the control-plane-facing profile without hosted tracker
assumptions.

#### Scenario: control-plane default profile resolves to `agentic-memory`

- GIVEN no explicit provider-specific MCP profile override
- WHEN work-tracking runtime policy resolves its default profile
- THEN the default MCP profile MUST be `agentic-memory`
- AND the `control_plane` provider mapping MUST also resolve to `agentic-memory`

#### Scenario: task-provider fallback follows the tracked local-first policy

- GIVEN no explicit task provider override at the task runtime boundary
- WHEN task provider resolution falls back to the tracked policy default
- THEN the fallback provider MUST resolve to `control_plane`
- AND the fallback path MUST NOT hard-code GitLab or any other hosted tracker
