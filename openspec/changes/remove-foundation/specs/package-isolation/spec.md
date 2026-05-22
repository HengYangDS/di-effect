# Delta for package-isolation

---

## ADDED Requirements

### Requirement: Retired Packages Leave No Package Surface

When a package is removed from the package topology, the repository MUST remove its source tree,
public module registry entry, package dependency contracts, IDE source roots, CI path rules, and
generated requirements references in the same change.

#### Scenario: removed package is absent from active package metadata

- GIVEN a package is retired from `.config/tooling/repo/package_metadata.toml`
- WHEN package metadata and dependency checks evaluate the repository
- THEN no active package metadata, requirements file, or dependency contract MAY reference the
  retired package
- AND generated package lists MUST exclude the retired package module

#### Scenario: removed package is absent from active runtime surfaces

- GIVEN a package source tree is deleted
- WHEN CI, IDE, MCP runtime, and import-boundary configuration are evaluated
- THEN those active surfaces MUST NOT reference the deleted package path or module name
- AND any remaining references MUST be limited to explicit retired-namespace guard checks or
  historical archives

## MODIFIED Requirements

### Requirement: Python 3.12 Epoch Retires Compatibility Package Boundaries

After the Python 3.12 epoch switch, shared runtime helpers MUST live under their canonical owning
packages. The repository MUST NOT keep compatibility packages as active packages, dependencies, or
import targets.

#### Scenario: canonical packages own migrated runtime helpers

- GIVEN runtime helper implementations are still required after the Python 3.12 epoch switch
- WHEN package imports and package metadata are inspected
- THEN callers MUST import those helpers from their canonical owning package
- AND no active package MUST depend on `di-effect-compat` or `di-effect-foundation`
- AND no active Python module MUST import `di_effect_compat` or `di_effect_foundation`
- AND active package metadata MUST declare the terminal Python 3.12-3.14 support window rather than
  the retired py36 compatibility range
