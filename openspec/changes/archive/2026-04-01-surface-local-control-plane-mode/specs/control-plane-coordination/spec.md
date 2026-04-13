# Delta for control-plane-coordination

______________________________________________________________________

## ADDED Requirements

### Requirement: Local-First Runtime Surfaces Report Mutation And Authority Planes

Local-first control-plane runtime surfaces MUST disclose when task mutation is happening under
`var/tools/agents/*` while executable authority is configured on another provider.

#### Scenario: doctor and status show split authority

- GIVEN work-tracking policy configures `youtrack` as the single-master provider
- AND `python -m di_effect_cli.agents.cli` is still mutating local control-plane state
- WHEN `doctor` or `status --json` renders the current runtime state
- THEN the output MUST include the local mutation plane
- AND it MUST include the configured authority plane
- AND it MUST say whether direct provider mutation is active

#### Scenario: generated board warns when local mutation and authority diverge

- GIVEN generated board output is refreshed from the local control-plane runtime
- AND the configured authority plane differs from the local mutation plane
- WHEN the board is rendered
- THEN it MUST state that the CLI is mutating local runtime state
- AND it MUST identify the configured authority provider
- AND it MUST warn that task lifecycle, claim, release, and note events remain local for that
  entrypoint
