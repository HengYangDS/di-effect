## ADDED Requirements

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

Every package MUST declare the Python range `>=3.12,<3.15`, and the test suite MUST run on Python
3.12, 3.13 and 3.14. Shared runtime helpers MUST live in the package that owns them; no package
MUST depend on, or import from, a removed forwarding package or compatibility namespace.

#### Scenario: package metadata states the range

- GIVEN the metadata of any package of this repository
- WHEN its required Python range is read
- THEN the range MUST be `>=3.12,<3.15`

#### Scenario: each supported version is exercised

- GIVEN the test suite is run for the supported Python versions
- WHEN an interpreter for 3.12, 3.13 or 3.14 is missing
- THEN the run MUST fail for that version and MUST NOT report it as passed or skipped

#### Scenario: canonical packages own migrated runtime helpers

- GIVEN a runtime helper that once lived in a forwarding package
- WHEN package imports and package metadata are inspected
- THEN callers MUST import the helper from its owning package
- AND no package MUST depend on a removed forwarding package

## REMOVED Requirements

### Requirement: Package Isolation

**Reason**: Product behaviour restated in `package-isolation`.

**Migration**: `Packages Install Independently With Declared Dependencies`.

### Requirement: Assembly Dependency Contract Interfaces Stay Canonical

**Reason**: Owned by ETHOS: the static provider judges lint, imports and types on native tools.

**Migration**: The `check` verb and the ETHOS static provider gate.

### Requirement: Worker-Fabric Concepts Live In Worker-Owned Namespaces

**Reason**: No product consumer: the kept packages hold no Temporal helper and no `workers` namespace. DR-0035 records that the Temporal worker modules and the `temporalio` dependency have left.

**Migration**: None: the requirement returns with a worker fabric that a kept package ships.

### Requirement: Release Train Metadata Advances Atomically

**Reason**: Product behaviour restated in `package-isolation`.

**Migration**: `One Version Source Drives Every Package`.

### Requirement: Package Data Layout Rejects Forbidden Module Directories

**Reason**: Owned by ETHOS: the paradigm owns names, size, the configuration plane and the toolchain verbs.

**Migration**: `ethos status` for the paradigm audit; the `bootstrap`, `check` and `fix` verbs of the toolchain.

### Requirement: Python 3.12 Epoch Retires Forwarding Package Boundaries

**Reason**: Product behaviour restated in `package-isolation`.

**Migration**: `Packages Declare The Supported Python Range`.

### Requirement: Package Topology Serves The DI-Effect Kernel Grammar

**Reason**: The subject is the repository's own governance tooling (package-topology doctrine of the transition kernel), which this Change retires.

**Migration**: None: the behaviour ends.

### Requirement: Package Topology Convergence Uses Core Grammar

**Reason**: The subject is the repository's own governance tooling (package-topology doctrine of the transition kernel), which this Change retires.

**Migration**: None: the behaviour ends.

### Requirement: Package Isolation Specifications Stay Formatter-Stable

**Reason**: Owned by ETHOS: `ethos lane format` and gate `source-format` own formatting.

**Migration**: `ethos lane format` and ETHOS gate `source-format`.
