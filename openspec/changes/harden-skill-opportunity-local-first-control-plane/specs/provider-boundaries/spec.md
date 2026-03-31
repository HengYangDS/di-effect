# Delta for provider-boundaries

---

## ADDED Requirements

### Requirement: Hosted Tracker Projections Preserve The Shared Task Contract

GitLab and YouTrack state adapters MUST project generated work-item descriptions into the shared
task-contract fields consumed by opportunity sync and control-plane planning.

#### Scenario: GitLab issue descriptions project shared contract fields

- GIVEN a GitLab issue description generated from the shared work-item markdown template
- WHEN the adapter loads task state
- THEN the projected task MUST expose `goal`, `acceptance`, `risk_budget`, `commit_type`,
  `responsible_agent_id`, and `files`
- AND `scope` and `priority` MAY fall back to description metadata when native labels are absent

#### Scenario: YouTrack issue descriptions project shared contract fields

- GIVEN a YouTrack issue description generated from the shared work-item markdown template
- WHEN the adapter loads task state
- THEN the projected task MUST expose `goal`, `acceptance`, `risk_budget`, `commit_type`,
  `responsible_agent_id`, and `files`
- AND adapter-native ids MAY remain available as supplemental provider metadata

### Requirement: Adapter Bootstrap Failures Return Neutral State Metadata

Hosted tracker state loading MUST degrade into neutral empty state plus machine-readable error
metadata instead of hard-crashing local-first planning flows.

#### Scenario: state bootstrap failure returns empty state with `state_error_*` metadata

- GIVEN a GitLab or YouTrack adapter cannot initialize its client or bootstrap provider state
- WHEN task state loading runs
- THEN it MUST return an empty task map
- AND the metadata MUST include `state_error`, `state_error_category`, and provider context for
  the failure
- AND downstream sync planners MUST be able to continue in preview-safe mode
