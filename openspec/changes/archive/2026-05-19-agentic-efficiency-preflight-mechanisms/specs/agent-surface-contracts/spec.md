# agent-surface-contracts Spec Delta

## ADDED Requirements

### Requirement: Agent Continuation Surfaces Expose Repair Posture

Agent continuation surfaces MUST expose compact repair posture for repeated local setup and strict
publication failures.

#### Scenario: continuation payloads name failure families

- GIVEN a promotion-readiness payload has failed strict-push precursor gates
- WHEN an agent reads the bounded continuation view
- THEN the view MUST expose the distinct failure families and first remediation action
- AND detailed command output MUST remain behind proof or command refs

#### Scenario: continuation payloads distinguish local setup posture

- GIVEN local artifact sinks or host environment surfaces are missing, stale, or auxiliary-drifted
- WHEN an agent reads the bounded continuation view
- THEN the view MUST distinguish blocking setup failures from advisory local setup work
- AND the next action MUST point to the smallest repo-owned bootstrap or proof command
