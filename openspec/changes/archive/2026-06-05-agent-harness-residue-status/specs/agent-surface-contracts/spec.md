# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Surface Maps Have A Read-Only Doctor

Repository governance checks MUST expose a read-only agent harness surface-map doctor that validates
the machine-readable harness map without creating a new harness authority.

#### Scenario: doctor validates required harness map structure

- GIVEN `docs/_meta/agent_harness_surface_map.json` exists
- WHEN `di-effect repo check governance agent-harness` runs
- THEN it MUST validate the map schema version, Tao chain, required surface family ids, legal Tao
  layers, legal authority axes, bounded external reference ids, conversation constraints,
  completeness tests, coverage findings, and residue status rows
- AND it MUST report missing or duplicate required ids before closeout

#### Scenario: doctor validates claim-bound residue status

- GIVEN the harness map declares coverage findings and residue status rows
- WHEN the agent harness check validates residue status
- THEN every coverage finding id MUST be represented by at least one residue status row
- AND each residue row MUST name an owner surface already declared by `surface_families`
- AND each closed residue row MUST include existing bounded proof refs
- AND each open residue row MUST include a next action
- AND each rejected residue row MUST include a rationale

#### Scenario: doctor validates canonical path boundaries

- GIVEN a surface family declares canonical paths
- WHEN the agent harness check inspects those paths
- THEN non-runtime paths MUST exist or glob-match in the current checkout
- AND `var/**` runtime state references MAY be absent in a clean checkout
- AND the check MUST NOT create runtime state while validating the map

#### Scenario: doctor preserves external-reference boundaries

- GIVEN the map cites external harness analogues such as OpenSpec upstream, Spec Kit, Superpowers,
  or MCP
- WHEN the agent harness check validates those references
- THEN each reference MUST keep a repository decision that frames it as evidence, reference,
  comparison, or non-authoritative input
- AND the check MUST NOT promote external references into repository authority
