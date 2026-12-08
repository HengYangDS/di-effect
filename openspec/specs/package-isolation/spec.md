# Package Isolation Specification

---

## Purpose

Package shape, package boundaries, and isolated dependency contracts.

---

## Requirements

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

### Requirement: Declaration-Only Package Roots Use Concrete Import Callers

Active documentation examples and tests MUST import public symbols from the concrete module declared
by the public import contract when the package root is declaration-only.

#### Scenario: computation examples use the concrete module

- GIVEN `di_effect_core.computation` is a declaration-only package root
- WHEN docs or tests import `Computation`
- THEN they MUST import it from `di_effect_core.computation.core`
- AND the repository MUST NOT add a package-root alias to preserve the old import shape

### Requirement: Optional Vendor SDKs Are Not Imported With Import Statements

A package module MUST NOT import, with an import statement outside a type-checking block, a
third-party distribution that a package of the repository declares as an extra, unless the module's
own package declares that distribution as a base dependency.

#### Scenario: an optional vendor SDK imported with an import statement fails

- GIVEN a package of the repository declares a third-party distribution as an extra
- WHEN a package module imports that distribution with an import statement outside a type-checking
  block, and the module's own package does not declare it as a base dependency
- THEN the repository's unit tests MUST fail and name the module, the line and the imported module

### Requirement: Modules Loaded By Name Belong To Declared Distributions

Every module that a package module loads by a literal name MUST belong to the standard library, to
the module's own package, or to a distribution that its own package declares as a base dependency or
in an extra.

#### Scenario: a module loaded by name from an undeclared distribution fails

- GIVEN a package module loads a module by a literal name
- WHEN that module belongs neither to the standard library, nor to the module's own package, nor to a
  distribution that its own package declares
- THEN the repository's unit tests MUST fail and name the module, the line and the loaded name

### Requirement: Optional Distributions Have Package Catalog Records

Every third-party distribution that a package declares as an extra MUST have a record in the package
catalog of `di-effect-core`, which maps it to its import path.

#### Scenario: an extra without a catalog record fails

- GIVEN a package declares a third-party distribution as an extra
- WHEN the package catalog holds no record for that distribution
- THEN the repository's unit tests MUST fail and name the distribution

### Requirement: Packages Install Independently With Declared Dependencies

Each package MUST install on its own and MUST declare, in its own metadata, every third-party and
internal package that its code imports. An import of a dependency the package does not declare MUST
fail the dependency check, and a declared internal dependency MUST be allowed by the import
contracts.

#### Scenario: a package installs alone

- GIVEN a clean environment on a supported Python version
- WHEN one package is installed with its declared dependencies only
- THEN importing that package's public modules MUST succeed

#### Scenario: an undeclared import fails the check

- GIVEN package code imports a third-party or internal package absent from its metadata
- WHEN the dependency check runs
- THEN the check MUST fail and name the package and the undeclared import

### Requirement: One Version Source Drives Every Package

Every package MUST carry the version stated in the repository's single version file, and each
dependency floor between packages of this repository MUST equal that version. A release MUST add a
section for its version to the root changelog.

#### Scenario: package versions and dependency floors align

- GIVEN the repository version file states `X.Y.Z`
- WHEN the packages are built
- THEN each built package MUST have version `X.Y.Z`
- AND each dependency floor on another package of this repository MUST be `>=X.Y.Z`

#### Scenario: release history names the version

- GIVEN maintainers cut release `X.Y.Z`
- WHEN the release is prepared
- THEN the root changelog MUST include a section for `X.Y.Z`

### Requirement: Packages Declare The Supported Python Range

Every package MUST declare the Python range `>=3.14,<3.15`, and the repository's declared
environment setup and its test suite MUST run on Python 3.14. Shared runtime helpers MUST live in
the package that owns them; no package MUST depend on, or import from, a removed forwarding package
or compatibility namespace.

#### Scenario: package metadata states the range

- GIVEN the metadata of any package of this repository
- WHEN its required Python range is read
- THEN the range MUST be `>=3.14,<3.15`

#### Scenario: the declared environment setup completes on the supported interpreter

- GIVEN a checkout of the repository with its pinned tools installed
- WHEN the repository's declared environment setup runs
- THEN it MUST complete and create the environment on the declared Python 3.14 interpreter

#### Scenario: each supported version is exercised

- GIVEN the test suite is run for the supported Python versions
- WHEN an interpreter for 3.14 is missing
- THEN the run MUST fail for that version and MUST NOT report it as passed or skipped

#### Scenario: canonical packages own migrated runtime helpers

- GIVEN a runtime helper that once lived in a forwarding package
- WHEN package imports and package metadata are inspected
- THEN callers MUST import the helper from its owning package
- AND no package MUST depend on a removed forwarding package

### Requirement: Declared Supply Tracks The Latest Stable Release Outside The Cooldown

Every resolved dependency, every pinned tool and every pinned CI action MUST name the latest stable
release that was published at least 24 hours before the resolution. A pre-release MUST NOT replace a
stable release, and a repository's own declared cooldown or floor wins over this one where it is
stricter.

#### Scenario: An eligible newer release is taken

- **WHEN** a dependency has a newer stable release published more than 24 hours ago, and the lock is
  resolved
- **THEN** that release is the version the lock records

#### Scenario: A release inside the cooldown waits

- **WHEN** a dependency's newest stable release was published less than 24 hours ago, and the lock
  is resolved
- **THEN** the previously resolved stable release stays in the lock

#### Scenario: A pinned tool names an eligible release

- **WHEN** a tool pin names a release older than the newest stable release that is outside the
  cooldown
- **THEN** the pin names that newest eligible release

#### Scenario: An exact version in a manifest is a pin

- **WHEN** a dependency manifest declares a dependency with an exact version, which resolving the
  lock never moves
- **THEN** that version names the newest stable release outside the cooldown, as a tool pin does

#### Scenario: A CI action is pinned to its latest release's commit

- **WHEN** a workflow pins an action by commit
- **THEN** that commit is the one the action's latest release tag names

#### Scenario: A stricter local declaration wins

- **WHEN** a repository declares a longer cooldown or a higher floor than this requirement implies
- **THEN** the local declaration is the one the supply follows

#### Scenario: A generated action pin belongs to the projection's owner

- **WHEN** a pinned CI action's commit is compiled from a generated projection that the repository
  does not author
- **THEN** the divergence from that action's latest eligible release MUST be recorded with the
  projection's owner
- **AND** the generated projection MUST NOT be hand-edited to move the pin

### Requirement: Every Manifest Names The Licence By One SPDX Expression

The root manifest and every package manifest SHALL declare the licence that the tracked `LICENSE`
grants as one SPDX expression, the same expression in each, and a package built with the declared
build backend MUST carry that expression as its licence expression rather than as free text.

#### Scenario: Every manifest declares the same expression

- **WHEN** the root manifest and the package manifests are read
- **THEN** each declares the licence as the SPDX expression `Apache-2.0`, and none declares it as a
  table of free text

#### Scenario: A built package carries the expression

- **WHEN** a package is built with a build backend release the manifest admits
- **THEN** its metadata names `Apache-2.0` as its licence expression
