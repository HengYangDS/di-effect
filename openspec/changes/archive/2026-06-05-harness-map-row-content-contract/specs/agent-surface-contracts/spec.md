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

#### Scenario: doctor validates row-level harness evidence content

- GIVEN the harness map carries external references, conversation constraints, completeness tests,
  coverage findings, and residue rows
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN the map-level `last_updated` value MUST be a valid `YYYY-MM-DD` date
- AND each external reference row MUST carry non-empty name, observed pattern, repository decision,
  and observed date content
- AND each external reference observed date MUST NOT exceed the map-level `last_updated` date
- AND each conversation constraint row MUST carry non-empty constraint text and non-empty
  `covered_by` references to map fields or repository artifacts
- AND each completeness test and coverage finding row MUST carry non-empty judgment content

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

#### Scenario: doctor blocks external vocabulary drift in agent authority

- GIVEN the harness map declares external reference models and agent activation authority surfaces
- WHEN `di-effect repo check governance agent-harness` validates those surfaces
- THEN it MUST fail if agent-entrypoint or active-directive authority text contains external
  analogue vocabulary such as `OpenSpec upstream`, `Spec Kit`, or `Superpowers`
- AND it MUST NOT fail for repo-local `OpenSpec` or `MCP` wording
- AND it MUST NOT scan research dossiers or OpenSpec rationale as agent-entrypoint authority

#### Scenario: doctor scans authority text through canonical line readers

- GIVEN the harness map selects agent-entrypoint or active-directive text paths for external
  vocabulary drift checks
- WHEN `di-effect repo check governance agent-harness` reads those paths
- THEN it MUST read line-oriented authority text through the canonical repository text IO boundary
- AND it MUST report line numbers without deriving lines through an ad hoc whole-text split boundary

#### Scenario: doctor rejects stale dossier claims for closed residue

- GIVEN the harness map marks a residue row as `closed`
- AND the map authority block names an analysis dossier
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN the check MUST fail if the dossier preserves a known stale "future work" phrase for that
  closed residue
- AND the check MUST NOT fail for unrelated open questions that are not registered stale phrases

#### Scenario: doctor rejects stale research ledger claims for settled residue

- GIVEN the harness map marks a residue row as `accepted` or `closed`
- AND the repository root research ledger has an agent harness row
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN the check MUST fail if the research ledger preserves a registered stale "future work" phrase
  for that settled residue
- AND the check MUST NOT infer drift from unrelated `Candidate` research lifecycle status
