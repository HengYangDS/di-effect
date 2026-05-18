## ADDED Requirements

### Requirement: Design-Prep Repo-Meta And Root-Layout Residue Stays Evidence-Only

Tracked design-prep resolution decisions MUST allow exact repo-meta and repo-root retained config
variants to close as rejected evidence when absorbing them would remove current executable ontology,
coverage, or root-layout contracts.

#### Scenario: retained repo-meta vocabulary rewrite is rejected

- GIVEN retained design-prep repo-meta files rename current control-plane terminology to registry or
  authority-surface wording
- AND current ADR, blueprint, live specs, and repo-meta docs still define the accepted control-plane
  authority model
- WHEN tracked exact-path resolutions classify those retained variants with decision `rejected`
- THEN terminal accounting MUST convert those paths to `closed_rejected`
- AND the retained design-prep worktree MUST NOT be mutated

#### Scenario: retained surface-role contract deletion is rejected

- GIVEN a retained design-prep surface-role config removes current coverage taxonomy, coverage
  contracts, or current surface rows
- AND repo ontology tooling consumes those contracts as executable governance facts
- WHEN tracked exact-path resolutions classify the retained variant with decision `rejected`
- THEN the current coverage taxonomy and coverage contracts MUST remain authoritative
- AND default triage MUST exclude that path from open config-policy follow-up buckets

#### Scenario: retained repo-root target layout is rejected

- GIVEN a retained design-prep repo-root layout downgrades the current schema or removes
  parser-backed root groups, required README entries, local runtime exceptions, or host-state
  sections
- OR it pre-admits absent future roots or retired executable roots
- WHEN tracked exact-path resolutions classify the retained variant with decision `rejected`
- THEN the current root-layout parser-backed contract MUST remain authoritative
- AND future semantic-root migration MUST require a dedicated governed change
