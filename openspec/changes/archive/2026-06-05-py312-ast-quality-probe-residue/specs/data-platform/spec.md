## ADDED Requirements

### Requirement: Data Platform Keeps Frameworks Behind Owned Contracts

The data platform MUST keep external framework integrations behind repo-owned contracts, registries,
and optional dependency boundaries until a concrete adapter contract promotes a framework into
production semantics.

#### Scenario: data-quality engines remain optional probes

- GIVEN active data-platform docs mention Great Expectations, Soda, or Pandera
- WHEN those docs describe validation, quality evidence, or platform service ownership
- THEN they MUST describe those engines as optional probes or compatibility lanes unless a concrete
  adapter contract promotes one
- AND repo-owned quality IR, registries, and contracts MUST remain the semantic owner for data
  quality meaning
