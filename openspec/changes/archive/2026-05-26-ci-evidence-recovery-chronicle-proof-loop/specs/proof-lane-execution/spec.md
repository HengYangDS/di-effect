## MODIFIED Requirements

### Requirement: Hosted CI Scheduler Incidents Keep Emulator And Remote Proof Separate

Hosted CI incident handling MUST distinguish repository/job-script proof from provider scheduler and
runner-assignment proof.

#### Scenario: emulator proves job script while remote created pipeline stays unassigned

- GIVEN a hosted GitLab pipeline remains in `created`
- AND its jobs have no runner assignment and no queued-duration measurement
- WHEN the matching local GitLab emulator job succeeds for the same commit and job script
- THEN the emulator result MUST be recorded as repository and job-script proof
- AND it MUST NOT be treated as proof that the remote provider scheduler assigned the original
  pipeline to a runner

#### Scenario: cancel and retry proves stale created pipeline recovery

- GIVEN a stale hosted GitLab pipeline is canceled and retried
- WHEN the retried jobs receive runner assignments and complete successfully
- THEN the incident MAY be classified as a stale provider scheduler state for the original pipeline
- AND the retained evidence MUST include the original stuck status, retry action, runner assignment
  posture after retry, and recovered status
- AND a successfully recovered same-row incident MUST close live opportunity projection while
  preserving the retained evidence for Chronicle-backed analysis

#### Scenario: local emulator proof stays scoped during recovery

- GIVEN local GitLab emulator proof succeeds for a hosted GitLab job script
- WHEN the remote provider pipeline is still in `created` with no runner assignment
- THEN the local proof MUST be used to rule out repository and job-script invalidity for the tested
  lane
- AND remote runner assignment MUST still require remote provider evidence such as runner id, queued
  duration, started timestamp, or a successful retried same-SHA pipeline
