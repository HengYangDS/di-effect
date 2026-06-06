# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Surface Maps Have A Read-Only Doctor

Repository governance checks MUST expose a read-only agent harness surface-map doctor that validates
the machine-readable harness map without creating a new harness authority.

#### Scenario: doctor rejects stale harness map schema versions

- GIVEN `docs/_meta/agent_harness_surface_map.json` carries feedback loops, routed review triggers,
  and deferred maintenance trigger refs
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN the agent harness map schema version MUST be `3`
- AND a stale v2 map MUST fail before closeout
- AND the check MUST remain read-only and MUST NOT generate runtime state

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: status report projects source map schema version

- GIVEN `docs/_meta/agent_harness_surface_map.json` declares a valid map schema version
- WHEN the read-only harness status report is built
- THEN the JSON report MUST include `map_schema_version` from the source map
- AND the JSON report schema version MUST be `12`
- AND the human-readable status report MUST render the map schema version
