## ADDED Requirements

### Requirement: Docs Physical Layout Uses Storage Boundaries

Governed docs layout MUST avoid encoding parallel semantic views as independent authored top-level
directories when an existing storage boundary or generated portal view already owns the role.

#### Scenario: onboarding lives under guides

- GIVEN onboarding documents are governed procedural guide surfaces
- WHEN maintainers organize the docs physical tree
- THEN onboarding documents MUST live under `docs/guides/onboarding/`
- AND `docs/onboarding/` MUST NOT remain an authored top-level docs root
- AND moved onboarding paths MUST have redirect metadata or stable-path handling when required

#### Scenario: zone maps are portal or generated views

- GIVEN zone navigation is a derived view over DocOS control-plane metadata
- WHEN maintainers organize the docs physical tree
- THEN zone-map content MUST live in `docs/portal/` or generated docs artifacts
- AND `docs/zones/` MUST NOT remain an authored top-level docs root
- AND the zone view MUST NOT become a second authority over registry, taxonomy, or stable paths

### Requirement: DocOS Fact Ledger Publishes Subject Closures

The generated DocOS fact ledger MUST expose subject closure rows derived from existing control
inputs instead of requiring agents to infer authority by prose search or a parallel ledger file.

#### Scenario: subject closures derive from existing inputs

- GIVEN registry entries, stable paths, OpenSpec capabilities, and registered machine documents
  exist
- WHEN DocOS artifacts are generated
- THEN `docs/_meta/fact_ledger.json` MUST include `subject_closures`
- AND each closure SHOULD include owner, authority, contract, proof, human, agent, machine, derived,
  chronicle, and gap fields when known
- AND missing fields MUST be reported in `gaps` rather than guessed
- AND no separate `subject_ledger.json` source or generated artifact is required
