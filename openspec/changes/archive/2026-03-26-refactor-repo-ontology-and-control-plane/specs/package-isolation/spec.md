# Delta for package-isolation

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Package Isolation

Each package under `packages/` MUST remain independently installable with explicit dependency declarations, and repository architecture truth MUST treat packages as realization assemblies or modules rather than as the sole owner of repo-wide semantics.

#### Scenario: Standalone install still works

- GIVEN a package such as `di-effect-core`
- WHEN it is installed in an empty virtualenv via `pip install .`
- THEN the installation MUST succeed without requiring undeclared sibling packages
- AND package isolation MUST continue to be validated through explicit dependency declarations

#### Scenario: Package reshaping preserves repo ontology

- GIVEN maintainers split, merge, or rename a package to better fit the repo ontology
- WHEN the control plane and proofs are updated
- THEN the package path MAY change without redefining the canonical owner of the underlying capability or asset
- AND migration MUST be validated through declared assembly or module identities plus proof contracts instead of path folklore alone
