## MODIFIED Requirements

### Requirement: Runtime Dependency Metadata Uses One Canonical Entry Per Requirement Name

Package runtime dependency metadata MUST keep exactly one canonical dependency entry for each
requirement name unless distinct markers or extras make multiple variants semantically necessary.

#### Scenario: duplicate runtime dependency without distinct semantics is removed

- GIVEN a package `pyproject.toml` lists the same requirement name more than once with identical
  semantics
- WHEN package metadata is normalized or reviewed
- THEN the duplicate entry MUST be removed
- AND the remaining entry MUST stay in the formatter-owned canonical position
- Acceptance: tests/unit/repository/test_package_isolation.py::test_no_manifest_repeats_a_requirement_in_one_list

#### Scenario: distinct marker variants remain allowed

- GIVEN a package dependency uses the same requirement name with different Python-version markers
- WHEN package metadata is normalized or reviewed
- THEN the marker-distinct variants MAY remain
- AND the ordering MUST continue to follow the canonical pyproject layout rules
- Acceptance: tests/unit/repository/test_package_isolation.py::test_distinct_marker_variants_are_not_duplicates

### Requirement: Governed Multi-File Concepts Own One Namespace

Governed library code MUST model one multi-file concept through one owned subpackage namespace
rather than through sibling prefix-family modules in the same directory. A prefix family that the
repository declares, with the reason it stays and the condition that removes it, is the only
exception.

#### Scenario: multi-file concept replaces prefix-family siblings with one namespace

- GIVEN a governed library concept has been split across multiple responsibility files
- WHEN that concept is added, or an existing one is touched or migrated
- THEN the concept MUST live under `<concept>/`
- AND sibling modules named `<concept>_<role>.py` MUST not remain the steady-state structure for
  that concept
- AND responsibility modules such as `api.py`, `loading.py`, `validation.py`, `types.py`, or
  `_shared.py` MUST live inside the owned namespace
- AND a prefix family that predates this rule MUST be declared with its reason and its removal
  condition, and a family absent from that declaration MUST fail the check
- Acceptance: tests/unit/repository/test_package_isolation.py::test_an_undeclared_prefix_family_is_reported, tests/unit/repository/test_package_isolation.py::test_declared_prefix_families_are_the_ones_in_the_tree

#### Scenario: package boundary stays declaration-only

- GIVEN a governed multi-file concept owns a subpackage namespace
- WHEN maintainers expose public imports for that concept
- THEN `<concept>/__init__.py` MUST hold no code: no public name and no `__all__`
- AND callers MUST import concrete submodules such as `<concept>.api` or other explicit modules
- AND package-root symbol re-exports MUST not become the public surface
- Acceptance: tests/unit/repository/test_package_isolation.py::test_every_package_init_is_declaration_only, tests/unit/repository/test_package_isolation.py::test_no_module_imports_a_symbol_from_a_package_root

### Requirement: Declaration-Only Package Roots Use Concrete Import Callers

Active documentation examples and tests MUST import public symbols from the concrete module declared
by the public import contract when the package root is declaration-only.

#### Scenario: computation examples use the concrete module

- GIVEN `di_effect_core.computation` is a declaration-only package root
- WHEN docs or tests import `Computation`
- THEN they MUST import it from `di_effect_core.computation.core`
- AND the repository MUST NOT add a package-root alias to preserve the old import shape
- Acceptance: tests/unit/repository/test_package_isolation.py::test_no_module_imports_a_symbol_from_a_package_root

### Requirement: Optional Vendor SDKs Are Not Imported With Import Statements

A package module MUST NOT import, with an import statement outside a type-checking block, a
third-party distribution that a package of the repository declares as an extra, unless the module's
own package declares that distribution as a base dependency.

#### Scenario: an optional vendor SDK imported with an import statement fails

- GIVEN a package of the repository declares a third-party distribution as an extra
- WHEN a package module imports that distribution with an import statement outside a type-checking
  block, and the module's own package does not declare it as a base dependency
- THEN the repository's unit tests MUST fail and name the module, the line and the imported module
- Acceptance: tests/unit/repository/test_vendor_imports.py::test_no_module_imports_an_optional_vendor_sdk_with_an_import_statement

### Requirement: Modules Loaded By Name Belong To Declared Distributions

Every module that a package module loads by a literal name MUST belong to the standard library, to
the module's own package, or to a distribution that its own package declares as a base dependency or
in an extra.

#### Scenario: a module loaded by name from an undeclared distribution fails

- GIVEN a package module loads a module by a literal name
- WHEN that module belongs neither to the standard library, nor to the module's own package, nor to a
  distribution that its own package declares
- THEN the repository's unit tests MUST fail and name the module, the line and the loaded name
- Acceptance: tests/unit/repository/test_vendor_imports.py::test_every_module_loaded_by_name_belongs_to_a_declared_distribution

### Requirement: Optional Distributions Have Package Catalog Records

Every third-party distribution that a package declares as an extra MUST have a record in the package
catalog of `di-effect-core`, which maps it to its import path.

#### Scenario: an extra without a catalog record fails

- GIVEN a package declares a third-party distribution as an extra
- WHEN the package catalog holds no record for that distribution
- THEN the repository's unit tests MUST fail and name the distribution
- Acceptance: tests/unit/repository/test_vendor_imports.py::test_every_optional_vendor_distribution_has_a_catalog_record

### Requirement: Packages Install Independently With Declared Dependencies

Each package MUST install on its own and MUST declare, in its own metadata, every third-party and
internal package that its code imports. An import of a dependency the package does not declare MUST
fail the dependency check, and a declared internal dependency MUST be allowed by the import
contracts.

#### Scenario: a package installs alone

- GIVEN a clean environment on a supported Python version
- WHEN one package is installed with its declared dependencies only
- THEN importing that package's public modules MUST succeed
- Acceptance: tests/unit/repository/test_package_isolation.py::test_a_package_installs_alone_and_imports_its_modules

#### Scenario: an undeclared import fails the check

- GIVEN package code imports a third-party or internal package absent from its metadata
- WHEN the dependency check runs
- THEN the check MUST fail and name the package and the undeclared import
- Acceptance: tests/unit/repository/test_package_isolation.py::test_an_undeclared_import_fails_the_dependency_check

### Requirement: One Version Source Drives Every Package

Every package MUST carry the version stated in the repository's single version file, and each
dependency floor between packages of this repository MUST equal that version. A release MUST add a
section for its version to the root changelog.

#### Scenario: package versions and dependency floors align

- GIVEN the repository version file states `X.Y.Z`
- WHEN the packages are built
- THEN each built package MUST have version `X.Y.Z`
- AND each dependency floor on another package of this repository MUST be `>=X.Y.Z`
- Acceptance: tests/unit/di_effect_core/test_package_versions.py::test_built_package_version_equals_the_version_file, tests/unit/di_effect_core/test_package_versions.py::test_built_package_floors_equal_the_version_file

#### Scenario: release history names the version

- GIVEN maintainers cut release `X.Y.Z`
- WHEN the release is prepared
- THEN the root changelog MUST include a section for `X.Y.Z`
- Acceptance: tests/unit/repository/test_package_isolation.py::test_the_changelog_names_the_released_version

### Requirement: Packages Declare The Supported Python Range

Every package MUST declare the Python range `>=3.14,<3.15`, and the repository's declared
environment setup and its test suite MUST run on Python 3.14. Shared runtime helpers MUST live in
the package that owns them; no package MUST depend on, or import from, a removed forwarding package
or compatibility namespace.

#### Scenario: package metadata states the range

- GIVEN the metadata of any package of this repository
- WHEN its required Python range is read
- THEN the range MUST be `>=3.14,<3.15`
- Acceptance: tests/unit/repository/test_package_isolation.py::test_every_manifest_declares_the_supported_range

#### Scenario: the declared environment setup completes on the supported interpreter

- GIVEN a checkout of the repository with its pinned tools installed
- WHEN the repository's declared environment setup runs
- THEN it MUST complete and create the environment on the declared Python 3.14 interpreter
- Acceptance: tests/unit/repository/test_interpreter_matrix.py::test_the_declared_setup_creates_the_environment_on_the_declared_interpreter, tests/unit/repository/test_repository_checks.py::test_the_declared_setup_is_the_task_the_pipelines_run

#### Scenario: each supported version is exercised

- GIVEN the test suite is run for the supported Python versions
- WHEN an interpreter for 3.14 is missing
- THEN the run MUST fail for that version and MUST NOT report it as passed or skipped
- Acceptance: tests/unit/repository/test_interpreter_matrix.py::test_a_missing_interpreter_fails_the_run

#### Scenario: canonical packages own migrated runtime helpers

- GIVEN a runtime helper that once lived in a forwarding package
- WHEN package imports and package metadata are inspected
- THEN callers MUST import the helper from its owning package
- AND no package MUST depend on a removed forwarding package
- Acceptance: tests/unit/repository/test_layer_direction.py::test_no_module_imports_a_removed_namespace, tests/unit/repository/test_layer_direction.py::test_an_import_of_a_retired_distribution_fails, tests/unit/repository/test_package_isolation.py::test_no_manifest_declares_a_removed_distribution

### Requirement: Every Manifest Names The Licence By One SPDX Expression

The root manifest and every package manifest SHALL declare the licence that the tracked `LICENSE`
grants as one SPDX expression, the same expression in each, and a package built with the declared
build backend MUST carry that expression as its licence expression rather than as free text.

#### Scenario: Every manifest declares the same expression

- **WHEN** the root manifest and the package manifests are read
- **THEN** each declares the licence as the SPDX expression `Apache-2.0`, and none declares it as a
  table of free text
- Acceptance: tests/unit/repository/test_license_declaration.py::test_the_root_and_nine_packages_are_read, tests/unit/repository/test_license_declaration.py::test_a_manifest_declares_the_licence_as_one_spdx_expression

#### Scenario: A built package carries the expression

- **WHEN** a package is built with a build backend release the manifest admits
- **THEN** its metadata names `Apache-2.0` as its licence expression
- Acceptance: tests/unit/repository/test_license_declaration.py::test_a_built_package_carries_the_licence_expression

## REMOVED Requirements

### Requirement: Declared Supply Tracks The Latest Stable Release Outside The Cooldown

**Reason**: The subject is the repository's declared third-party supply, not the shape of one
package. Its seven scenarios name no test, and the lock, the tool pins and the CI action pins that
would satisfy it are refreshed by a Change of their own, so this capability keeps only what a
package owns.

**Migration**: The requirement moves unchanged to the new capability `declared-supply`, whose
binding and supply refresh are that later Change's work.
