# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Local-First Authority Projection Uses One Explicit Dry-Run Surface

The local-first `agents` CLI MUST project task state into the configured authority only through one
explicit command surface that defaults to dry-run.

#### Scenario: project dry-run plans authority mutations without writing the provider

- GIVEN local runtime task state exists under `control_plane`
- WHEN an operator runs `python -m di_effect_cli.agents.cli project`
- THEN the command MUST load local runtime state and authority state
- AND it MUST write a report describing planned create, update, transition, or close-stale actions
- AND it MUST NOT mutate the authority provider

#### Scenario: project apply performs authority mutations explicitly

- GIVEN a valid authority provider is configured and ready
- WHEN an operator runs `python -m di_effect_cli.agents.cli project --apply`
- THEN the command MAY create, update, transition, or close authority tasks to match local runtime
- AND the command MUST persist a machine-readable projection report

#### Scenario: project is rejected when authority is local control plane

- GIVEN the configured authority plane is `control_plane`
- WHEN an operator runs `python -m di_effect_cli.agents.cli project`
- THEN the command MUST fail closed
- AND it MUST state that explicit provider projection is not required
