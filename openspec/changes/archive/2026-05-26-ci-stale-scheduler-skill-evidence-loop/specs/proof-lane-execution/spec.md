## ADDED Requirements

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

### Requirement: Local Prose Gate Duplicates Stay In Quality Gate Triage

Repeated local prose-gate output MUST be classified as quality-gate output aggregation unless a
hosted-only semantic diagnostic drift is proven.

#### Scenario: local Vale duplicate output preserves semantic owner

- GIVEN local policy or docs output repeats the same Vale/prose semantic diagnostic
- AND the diagnostic is reproducible outside hosted CI
- WHEN the agent classifies the failure
- THEN `di-effect-quality-gate-triage` MUST remain the owner
- AND the agent MUST preserve the first semantic diagnostic
- AND the agent MUST identify whether the duplicate emission came from chunked docs checks, strict
  audit aggregation, or Vale executable output before changing tools or prose rules
