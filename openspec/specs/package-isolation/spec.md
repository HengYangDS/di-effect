# Package Isolation Specification

---

## Purpose

Package shape, package boundaries, and isolated dependency contracts.

---
## Requirements
### Requirement: Package Isolation

Each package under [`packages/`](../../../packages/) MUST remain independently installable with explicit dependency
declarations, repository architecture truth MUST treat packages as realization assemblies or modules
rather than as the sole owner of repo-wide semantics, and package code imports MUST stay aligned
with declared package metadata and canonical assembly dependency contracts.

#### Scenario: Standalone install still works

- GIVEN a package such as `di-effect-core`
- WHEN it is installed in an empty virtualenv via `pip install .`
- THEN the installation MUST succeed without requiring undeclared sibling packages
- AND package isolation MUST continue to be validated through explicit dependency declarations

#### Scenario: Package code imports stay declared and contract-permitted

- GIVEN package source code imports an internal sibling assembly
- WHEN repository validation inspects the package source tree
- THEN the imported assembly MUST be declared in the package metadata
- AND the declared edge MUST remain permitted by the canonical assembly dependency contracts

#### Scenario: Package-internal module edges stay contract-permitted

- GIVEN package source code imports another module from the same governed assembly
- WHEN repository validation inspects the assembly source tree
- THEN the source and target MUST resolve through the owning assembly plus typed RepoOS `Module`
  identities
- AND the internal edge MUST remain permitted by the canonical module dependency contracts

#### Scenario: Package reshaping preserves repo ontology

- GIVEN maintainers split, merge, or rename a package to better fit the repo ontology
- WHEN the control plane and proofs are updated
- THEN the package path MAY change without redefining the canonical owner of the underlying
  capability or asset
- AND migration MUST be validated through declared assembly or module identities plus proof
  contracts instead of path folklore alone

### Requirement: Runtime Dependency Metadata Uses One Canonical Entry Per Requirement Name

Package runtime dependency metadata MUST keep exactly one canonical dependency entry for each
requirement name unless distinct markers or extras make multiple variants semantically necessary.

#### Scenario: duplicate runtime dependency without distinct semantics is removed

- GIVEN a package `pyproject.toml` lists the same requirement name more than once with identical
  semantics
- WHEN package metadata is normalized or reviewed
- THEN the duplicate entry MUST be removed
- AND the remaining entry MUST stay in the formatter-owned canonical position

#### Scenario: distinct marker variants remain allowed

- GIVEN a package dependency uses the same requirement name with different Python-version markers
- WHEN package metadata is normalized or reviewed
- THEN the marker-distinct variants MAY remain
- AND the ordering MUST continue to follow the canonical pyproject layout rules
