## MODIFIED Requirements

### Requirement: project dry-run plans authority mutations without writing the provider

Local-first control-plane runtime surfaces MUST keep task mutation local. Provider projection MUST
run through the registered work-tracking workflow command surface, which defaults to dry-run.

#### Scenario: workflow projection dry-run plans provider mutations without writing the target

- GIVEN local runtime task state exists under `control_plane`
- WHEN an operator runs
  `di-effect repo workflow projection --source-provider control_plane --target-provider gitlab
  --dry-run`
- THEN the command MUST load source and target provider task state
- AND it MUST write a report describing planned create, update, transition, or close-stale actions
- AND it MUST NOT mutate the target provider

#### Scenario: workflow projection apply performs provider mutations explicitly

- GIVEN valid source and target providers are configured and ready
- WHEN an operator runs
  `di-effect repo workflow projection --source-provider control_plane --target-provider gitlab
  --apply`
- THEN the command MAY create, update, transition, or close target-provider tasks to match source
  task state
- AND it MUST persist a machine-readable projection report

#### Scenario: local control-plane surfaces do not own provider projection

- GIVEN the configured authority plane is `control_plane`
- WHEN local-first control-plane command surfaces handle task lifecycle, claim, release, note, or
  status operations
- THEN they MUST NOT perform provider projection side effects
- AND provider projection MUST remain routed through the registered work-tracking workflow command
  surface

## RENAMED Requirements

### Requirement: project apply performs authority mutations explicitly

- FROM: project dry-run plans authority mutations without writing the provider
- TO: workflow projection dry-run plans provider mutations without writing the target
- Reason: provider projection is owned by the registered repo workflow command-plane surface.

### Requirement: project is rejected when authority is local control plane

- FROM: project apply performs authority mutations explicitly
- TO: workflow projection apply performs provider mutations explicitly
- Reason: provider mutation is applied by the work-tracking workflow projection runtime.

### Requirement: Local-First Authority Projection Uses Repo Workflow Surface

- FROM: project is rejected when authority is local control plane
- TO: local control-plane surfaces do not own provider projection
- Reason: local-first control-plane task surfaces keep mutation local and do not expose provider
  projection semantics.
