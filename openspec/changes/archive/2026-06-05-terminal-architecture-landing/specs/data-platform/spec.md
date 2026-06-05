# Delta for data-platform

## MODIFIED Requirements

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

#### Scenario: terminal data frameworks remain target-design until promoted

- GIVEN terminal architecture records mention SeaTunnel, DolphinDB, Arrow, Parquet, Zarr, or Rust
  hot-path roles
- WHEN active docs or architecture projections describe support status for those roles
- THEN the role MUST remain `target-design` unless tracked promotion evidence refs exist
- AND active docs MUST NOT describe those roles as current support without a target-design,
  unsupported, deferred, or not-current qualifier
- AND data-platform target topology remains the owner for SeaTunnel and DolphinDB target details
