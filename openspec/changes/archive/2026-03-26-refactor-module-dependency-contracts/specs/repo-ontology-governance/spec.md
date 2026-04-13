# Delta for repo-ontology-governance

______________________________________________________________________

## ADDED Requirements

### Requirement: Assembly-Internal Dependency Policies Bind To Typed Module Identities

The repository MUST bind assembly-internal dependency contract rows to RepoOS `Module` IDs plus
owning `Assembly` IDs so intra-assembly structure stays typed when paths or package shapes change.

#### Scenario: Module contract row stays RepoOS-aligned

- GIVEN a canonical module dependency contract row
- WHEN repository policy loads that row
- THEN the row MUST declare a `mod:` source scope ID and `pkg:` owning assembly ID
- AND every allowed dependency target MUST resolve to another `mod:` ID inside that same assembly

#### Scenario: Module identity survives internal reorganization

- GIVEN maintainers move files between governed directories inside one assembly
- WHEN they keep the same module-scope identity and update owned paths
- THEN the repository MUST treat that as internal storage relocation instead of semantic
  replacement
- AND downstream proofs MUST continue to resolve the contract through the stable typed IDs
