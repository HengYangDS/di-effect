# Package Isolation Specification

---

## Purpose

Package shape, package boundaries, and isolated dependency contracts.

---
## Requirements
### Requirement: Package Isolation

Each package MUST remain independently installable with explicit dependency declarations.

#### Scenario: Package reshaping preserves repo ontology (Fold: collections & text)
- GIVEN `di-effect-stdlib (collections.bidict)` (bidict) and `di-effect-stdlib (text)` (inflection, humanize) were thin shells.
- WHEN their residue is fully absorbed into `di-effect-stdlib`.
- THEN the original packages MUST be removed from the active package set.
- AND `di-effect-stdlib` MUST declare the absorbed dependencies as optional capability extras.
- AND internal dependency contracts MUST be updated to remove the erased assemblies.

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

### Requirement: Governed Multi-File Concepts Own One Namespace

Governed library code MUST model one multi-file concept through one owned subpackage namespace
rather than through sibling prefix-family modules in the same directory.

#### Scenario: multi-file concept replaces prefix-family siblings with one namespace

- GIVEN a governed library concept has been split across multiple responsibility files
- WHEN maintainers touch or migrate that concept
- THEN the concept MUST live under `<concept>/`
- AND sibling modules named `<concept>_<role>.py` MUST not remain the steady-state structure for
  that concept
- AND responsibility modules such as `api.py`, `loading.py`, `validation.py`, `types.py`, or
  `_shared.py` MUST live inside the owned namespace

#### Scenario: package boundary stays declaration-only

- GIVEN a governed multi-file concept owns a subpackage namespace
- WHEN maintainers expose public imports for that concept
- THEN `<concept>/__init__.py` MUST remain boundary-only with `__all__ = []`
- AND callers MUST import concrete submodules such as `<concept>.api` or other explicit modules
- AND package-root symbol re-exports MUST not become the public surface

### Requirement: Assembly Dependency Contract Interfaces Stay Canonical

Package isolation validation MUST expose one canonical assembly dependency contract policy interface
and one canonical gate entrypoint. Legacy tier-dependency aliases MUST not remain as the steady-state
compatibility surface.

#### Scenario: package boundary validation uses canonical naming only

- GIVEN package boundary validation is executed from repo-local policy gates or operator docs
- WHEN maintainers resolve the governing policy module or gate entrypoint
- THEN they MUST use the canonical assembly dependency contract surfaces
- AND legacy tier-dependency alias modules, scripts, and environment-variable names MUST not be
  required

#### Scenario: obsolete compatibility residue is removed from active governance surfaces

- GIVEN active docs, release notes, or lint baselines describe package boundary validation
- WHEN maintainers update or validate the repo
- THEN those active surfaces MUST refer to assembly dependency contracts instead of tier dependencies
- AND deleted alias tests or modules MUST not remain in active lint baselines

