# proof-lane-execution Spec Delta

## ADDED Requirements

### Requirement: Strict Promotion Preflight Is Classified

Strict promotion preflight MUST expose stable failure families and local artifact sink posture so
agents can repair repeated strict-push blockers before publication.

#### Scenario: promotion-readiness gate rows carry failure classes

- GIVEN promotion-readiness evaluates strict-push precursor gates
- WHEN a gate row is emitted
- THEN the row MUST include a stable failure class such as generated-artifact, openspec-lifecycle,
  markdown-format, dependency-contract, whitespace, or changed-tests
- AND the summary MUST expose the distinct failed classes without embedding full command output

#### Scenario: local artifact sinks are visible before strict push

- GIVEN a strict-push precursor graph includes generated artifacts under `var/artifacts`
- WHEN promotion-readiness builds its payload
- THEN the payload MUST include a bounded local artifact sink summary with sink count, missing sink
  count, missing refs, and bootstrap commands
- AND missing local sinks MUST remain advisory until the corresponding read-only check fails
