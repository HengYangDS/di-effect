# kernel Specification Delta

## ADDED Requirements

### Requirement: Stale Agent Detection

The control plane MUST identify and warn about agents whose heartbeats are older than 120 seconds.

#### Scenario: Stale Warning on Board

- Given a stale pulse file (>120s old)
- When the board is synchronized
- Then the agent status MUST be displayed as 'stale' with its age.
