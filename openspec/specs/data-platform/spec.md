# data-platform Specification

## Purpose
TBD - created by archiving change data-platform-stage-2. Update Purpose after archive.
## Requirements
### Requirement: REQ-PIT-001
The platform MUST support point-in-time recovery.

#### Scenario: recover-point-in-time
- When a series of CDC events are recorded in the chronicle.
- Then the platform MUST be able to recover the state of any dataset at a specific PIT.
- And the recovered state MUST match the expected state at that timestamp.

