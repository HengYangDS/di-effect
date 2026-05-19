# proof-lane-execution Spec Delta

## MODIFIED Requirements

### Requirement: Strict Promotion Preflight Is Classified

Strict promotion preflight MUST expose stable failure families and local artifact sink posture so
agents can repair repeated strict-push blockers before publication.

#### Scenario: handoff recovery participates in the shared promotion graph

- GIVEN strict promotion-readiness builds its generated-artifact and proof gate graph
- WHEN handoff recovery contract posture is required by policy or delegation recovery checks
- THEN the graph MUST include the handoff recovery contract generator and checker as a normal
  promotion-readiness gate
- AND the gate MUST carry a stable failure class and remediation command like other local artifact
  checks

#### Scenario: local proof and report sinks are visible before strict push

- GIVEN promotion-readiness builds its local setup posture
- WHEN proof or report roots are missing in a fresh linked task worktree
- THEN the payload MUST expose those surfaces as advisory setup work with repo-owned repair commands
- AND the readiness verdict MUST remain governed by explicit strict gates and proof freshness rather
  than by hidden local directory assumptions

### Requirement: Stage Gates Project From One Promotion Graph

Promotion readiness, task closeout, publication, and strict push MUST be described as stage
projections of one gate graph where possible, so late failures move earlier without splitting policy
ownership.

#### Scenario: strict-push repair loop is projected before publication

- GIVEN strict push would run policy, changed tests, hosted CI template sync, and local artifact
  checks
- WHEN promotion-readiness runs with checks and proof recording
- THEN the resulting proof SHOULD be sufficient for the execution capsule to recommend direct strict
  push without another discovery loop
- AND any remaining blocker MUST be classified by gate id, failure class, or local setup posture
