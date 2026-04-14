# Delta Spec: package-isolation

---

## Modified Requirements

### Requirement: Package Isolation

Each package MUST remain independently installable with explicit dependency declarations.

#### Scenario: Package reshaping preserves repo ontology (Fold: collections & text)
- GIVEN `di-effect-collections` (bidict) and `di-effect-text` (inflection, humanize) were thin shells.
- WHEN their residue is fully absorbed into `di-effect-stdlib`.
- THEN the original packages MUST be removed from the active package set.
- AND `di-effect-stdlib` MUST declare the absorbed dependencies as optional capability extras.
- AND internal dependency contracts MUST be updated to remove the erased assemblies.
