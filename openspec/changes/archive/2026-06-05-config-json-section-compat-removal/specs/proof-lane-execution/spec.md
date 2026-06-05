## MODIFIED Requirements

### Requirement: Strict Push Proof Uses Canonical Governance Surfaces

Strict push proof lanes MUST keep package-owned command result access behind canonical accessors,
MUST publish repo-owned example proof references through the public `di-effect` command plane, MUST
keep optional dependency catalog metadata aligned with tracked package release metadata, and MUST
enforce canonical text, JSON, TOML, and external decode boundaries before branch synchronization
proceeds. Strict push proof fixtures MUST also avoid retired responsible-agent alias terminology in
opportunity and skill-proof scopes so the full policy residue boundary can run as part of
publication.

#### Scenario: push proof repair clears governed drift

- GIVEN a strict branch-publication proof runs before synchronizing `dev`
- WHEN command-result, transition profile, or optional dependency metadata drift is present
- THEN the proof lane MUST fail with focused governance diagnostics
- AND the repair MUST update the canonical source of truth rather than bypassing the diagnostic
- AND the full fast pytest lane MUST pass before task closeout

#### Scenario: strict push text-boundary repair uses canonical helpers

- GIVEN a strict branch-publication proof runs before synchronizing `dev`
- WHEN governed runtime or test surfaces read JSON, write JSON, read text, open text handles, or
  decode external bytes
- THEN those surfaces MUST use the canonical stdlib, process-result, or test helper boundary instead
  of direct `json`, `Path.read_text`, `Path.open`, or best-effort `bytes.decode` calls
- AND the text-boundary proof MUST pass before task closeout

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
- WHEN the full policy evaluates root artifacts
- THEN the missing recovery artifact MUST NOT fail root artifact policy
- AND the full policy MUST continue evaluating the remaining proof steps

#### Scenario: strict publication proof rejects retired alias fixtures

- GIVEN strict branch publication runs the full policy residue boundary against changed skill proof
  and opportunity tests
- WHEN test fixtures describe skill metadata, activation contracts, or relation-proof acceptance
- THEN they MUST use the current subject and primary-skill vocabulary
- AND they MUST NOT reintroduce retired responsible-agent alias markers

#### Scenario: config loaders reject retired TOML extension aliases

- GIVEN active package or tool code loads TOML configuration or TOML-like health override input
- WHEN the loader accepts repository-default config file extensions
- THEN `.toml` MUST be the only default TOML file extension
- AND the retired `.tml` extension alias MUST NOT be accepted by default loaders or active data-map
  health override routing

#### Scenario: config sections require TOML config files

- GIVEN active package or tool code loads CLI config defaults
- WHEN a config section is requested
- THEN TOML config files MUST resolve the section as a TOML table path
- AND JSON config files MUST be accepted only as top-level machine mappings
- AND non-TOML config files with a requested section MUST fail closed
- AND doctor config template/export surfaces MUST NOT generate section-scoped JSON payloads
