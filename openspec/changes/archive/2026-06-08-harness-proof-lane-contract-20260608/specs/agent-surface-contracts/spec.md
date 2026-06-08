# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Surface Maps Have A Read-Only Doctor

Repository governance checks MUST expose a read-only agent harness surface-map doctor that validates
the machine-readable harness map without creating a new harness authority.

#### Scenario: doctor rejects stale harness map schema versions

- GIVEN `docs/_meta/agent_harness_surface_map.json` carries feedback loops, routed review triggers,
  deferred maintenance trigger refs, and surface proof lane refs
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN the agent harness map schema version MUST be `4`
- AND a stale v3 map MUST fail before closeout
- AND the check MUST remain read-only and MUST NOT generate runtime state

#### Scenario: doctor validates surface proof lane refs

- GIVEN a surface family declares canonical paths and proof lane refs
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN every surface family MUST carry non-empty `proof_lane_refs`
- AND each proof lane ref MUST point at a repository-local artifact
- AND proof lane refs MUST NOT point at runtime `var/**` state
- AND proof lane refs MUST NOT create a second lifecycle authority beside OpenSpec or Tao

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: status report projects surface proof lane refs

- GIVEN `docs/_meta/agent_harness_surface_map.json` declares surface proof lane refs
- WHEN the read-only harness status report is built
- THEN each surface family row MUST project `proof_lane_refs`
- AND the summary MUST include the surface proof lane ref count
- AND the JSON report schema version MUST be `13`
- AND the human-readable status report MUST render surface proof lane refs without treating them as
  lifecycle authority

#### Scenario: trigger applicability CLI uses canonical changed-scope runtime

- GIVEN `di-effect repo check governance agent-harness-trigger-applicability` resolves changed-scope
  CLI arguments
- WHEN the runtime changed-scope parser module is renamed or narrowed
- THEN the harness CLI MUST import the canonical changed-scope runtime parser directly
- AND it MUST NOT retain removed runtime-support import aliases
