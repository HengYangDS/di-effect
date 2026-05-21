# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Strict Push Proof Uses Canonical Governance Surfaces

Strict push proof lanes MUST keep package-owned command result access behind canonical accessors,
MUST publish repo-owned example proof references through the public `di-effect` command plane, MUST
keep optional dependency catalog metadata aligned with tracked package release metadata, and MUST
enforce canonical text, JSON, TOML, and external decode boundaries before branch synchronization
proceeds. Strict push proof fixtures MUST also avoid retired responsible-agent alias terminology in
opportunity and skill-proof scopes so the full policy residue boundary can run as part of
publication.

#### Scenario: skills proof repair clears TOML and text-boundary drift

- GIVEN a strict branch-publication proof evaluates the tracked skills opportunity and activation
  surfaces
- WHEN those surfaces load TOML sidecars, read skill Markdown, scan references, or write TOML test
  fixtures
- THEN production code MUST use canonical stdlib text or TOML loaders
- AND tests MUST use canonical TOML fixture helpers for TOML files
- AND portability import and text-boundary checks MUST pass before task closeout

#### Scenario: clean full policy accepts missing handoff recovery artifact

- GIVEN a Docker full-policy run has no session handoff batch under `var/reports/handoffs`
- AND `var/artifacts/handoffs/recovery_contract.json` is absent
- WHEN the handoff recovery contract checker runs
- THEN it MUST report a valid empty state
- AND it MUST continue to fail when handoff batches exist but the contract artifact is missing

#### Scenario: strict publication proof rejects retired alias fixtures

- GIVEN strict branch publication runs the full policy residue boundary against changed skill proof
  and opportunity tests
- WHEN test fixtures describe skill metadata, activation contracts, or relation-proof acceptance
- THEN they MUST use the current subject and primary-skill vocabulary
- AND they MUST NOT reintroduce retired responsible-agent alias markers
