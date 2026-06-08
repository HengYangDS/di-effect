# Repo Ontology Governance Delta: retired-term target cleanup

## MODIFIED Requirements

### Requirement: Repo-Wide Meta Plane Stays Separate From Domain Control Planes

The repository MUST place repo-wide ontology and projection inputs under
`.config/tooling/repo/meta/` and MUST keep domain-specific control planes authoritative only for
their own domains.

#### Scenario: active-scope vocabulary targets resolve to current files

- GIVEN `.config/tooling/repo/meta/vocabulary.toml` declares active-scope target paths for retired
  term scanning
- WHEN the retired-term governance gate loads the tracked policy
- THEN every declared active-scope target path MUST resolve to an existing tracked file
- AND archived planning paths MUST NOT remain listed as active-scope target surfaces
