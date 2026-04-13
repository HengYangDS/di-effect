# Provider Boundaries Specification

______________________________________________________________________

## Purpose

Provider adapter boundary contracts across neutral ports.

______________________________________________________________________

## Requirements

### Requirement: Provider Boundary Isolation

Each work-tracking provider adapter MUST implement the `ControlPlanePort` interface without leaking provider-specific types across the boundary.

#### Scenario: Provider-specific type leak

- GIVEN a provider adapter returns a provider-specific object
- WHEN the boundary check inspects return types
- THEN a violation MUST be reported

### Requirement: Hosted Tracker Projections Preserve The Shared Task Contract

GitLab and optional compatibility tracker state adapters MUST project generated work-item
descriptions into the shared task-contract fields consumed by opportunity sync and control-plane
planning.

#### Scenario: GitLab issue descriptions project shared contract fields

- GIVEN a GitLab issue description generated from the shared work-item markdown template
- WHEN the adapter loads task state
- THEN the projected task MUST expose `goal`, `acceptance`, `risk_budget`, `commit_type`,
  `responsible_agent_id`, and `files`
- AND `scope` and `priority` MAY fall back to description metadata when native labels are absent

#### Scenario: compatibility tracker descriptions project shared contract fields

- GIVEN a compatibility tracker issue description generated from the shared work-item markdown template
- WHEN the adapter loads task state
- THEN the projected task MUST expose `goal`, `acceptance`, `risk_budget`, `commit_type`,
  `responsible_agent_id`, and `files`
- AND adapter-native ids MAY remain available as supplemental provider metadata

#### Scenario: shared description metadata backfills tracker-native task state fields

- GIVEN a managed GitLab or compatibility tracker item uses the shared work-item markdown template
- WHEN tracker-native labels, tags, or fields omit shared state hints
- THEN adapters MUST parse the shared description metadata through the common description parser
- AND `scope` and `priority` MUST remain recoverable from description metadata
- AND compatibility tracker status fallback MUST also honor the shared description metadata

### Requirement: Adapter Bootstrap Failures Return Neutral State Metadata

Hosted tracker state loading MUST degrade into neutral empty state plus machine-readable error
metadata instead of hard-crashing local-first planning flows.

#### Scenario: state bootstrap failure returns empty state with `state_error_*` metadata

- GIVEN a GitLab or compatibility tracker adapter cannot initialize its client or bootstrap provider state
- WHEN task state loading runs
- THEN it MUST return an empty task map
- AND the metadata MUST include `state_error`, `state_error_category`, and provider context for
  the failure
- AND downstream sync planners MUST be able to continue in preview-safe mode
