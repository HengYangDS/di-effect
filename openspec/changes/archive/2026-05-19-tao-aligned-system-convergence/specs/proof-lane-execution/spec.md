# proof-lane-execution Spec Delta

## ADDED Requirements

### Requirement: Stage Gates Project From One Promotion Graph

Promotion readiness, task closeout, publication, and strict push MUST be described as stage
projections of one gate graph where possible, so late failures move earlier without splitting policy
ownership.

#### Scenario: convergence payload names the shared gate source

- GIVEN the execution capsule builds Tao convergence posture
- WHEN it summarizes promotion-readiness gates
- THEN it MUST name promotion readiness as the shared gate source
- AND it MUST expose task-closeout, publication, and strict-push as stage projections over that
  source

#### Scenario: full policy remains left-shifted

- GIVEN the promotion gate graph includes full policy
- WHEN the convergence payload summarizes strict publication readiness
- THEN it MUST include `policy-full` among the gate ids
- AND it MUST treat strict-push surprise as a residual to move earlier, not a separate push-only
  workflow
