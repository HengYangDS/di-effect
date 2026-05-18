# Delta for package-isolation

---

## MODIFIED Requirements

### Requirement: Package Isolation

Each package under [`packages/`](../../../packages/) MUST remain independently installable with
explicit dependency declarations, repository architecture truth MUST treat packages as realization
assemblies or modules rather than as the sole owner of repo-wide semantics, and package code imports
MUST stay aligned with declared package metadata and canonical assembly dependency contracts.

#### Scenario: Package reshaping preserves repo ontology (Fold: collections & text)

- GIVEN `di-effect-stdlib (collections.bidict)` (bidict) and `di-effect-stdlib (text)` (inflection,
  humanize) were thin shells.
- WHEN their residue is fully absorbed into `di-effect-stdlib`.
- THEN the original packages MUST be removed from the active package set.
- AND `di-effect-stdlib` MUST declare the absorbed dependencies as optional capability extras.
- AND internal dependency contracts MUST be updated to remove the erased assemblies.

#### Scenario: package pyproject metadata follows canonical formatter order

- GIVEN a package `pyproject.toml` declares internal package dependencies
- WHEN maintainers update package metadata or prepare a strict push proof
- THEN the package pyproject file MUST match the canonical package pyproject formatter output
- AND dependency membership and version floors MUST remain unchanged unless the task explicitly owns
  a dependency contract change

#### Scenario: strict push package imports match assembly contracts

- GIVEN a package declares and imports an internal runtime dependency
- WHEN strict publication proof evaluates assembly dependency and package import contracts
- THEN the assembly contract MUST allow that internal dependency or the package metadata/imports
  MUST be changed together
- AND the package import contract MUST pass without relying on publication bypass flags
