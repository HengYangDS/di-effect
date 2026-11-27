## ADDED Requirements

### Requirement: Support Claims State Current Or Target Status

Data-platform documentation and command output MUST state, for each tool, runtime or platform centre
they name, whether its support is current or target design. A target-design selection MUST NOT be
presented as implemented support until tracked code and passing tests exist for it.

#### Scenario: selected target centers are not current support claims

- GIVEN a target design selects SeaTunnel, OpenMetadata or another future platform centre
- WHEN documentation or command output describes repository support
- THEN the claim MUST state whether the centre is current, target design or absent
- AND a target-design selection MUST NOT be presented as implemented support

#### Scenario: gap registers bind target ambition to current code evidence

- GIVEN a data-platform target is stronger than the current implementation
- WHEN maintainers plan a landing slice
- THEN the plan MUST name the current code that will be extended
- AND it MUST name the missing test or runtime surface that keeps the target from being current

### Requirement: Data Quality Engines Stay Optional Behind Built-In Checks

The data platform MUST evaluate its built-in quality checks with no external quality engine
installed. External engines MUST remain optional integrations recorded in the quality integration
registry; documentation MUST describe them as optional unless an adapter makes one required.

#### Scenario: built-in checks run without an external engine

- GIVEN no external data-quality engine is installed
- WHEN built-in quality checks are evaluated against a dataset
- THEN the evaluation MUST return a report of each check's outcome

#### Scenario: data-quality engines remain optional probes

- GIVEN documentation mentions Great Expectations or dbt
- WHEN it describes validation or quality evidence
- THEN it MUST describe those engines as optional integrations
- AND the built-in checks and their registry MUST remain the owner of data-quality meaning

### Requirement: Kolmogorov-Smirnov Drift Compares Complete Empirical Distributions

The KS drift check MUST measure the largest gap between the empirical cumulative distributions of
the reference and current data, taken after all observations at each distinct value, so that tied
and repeated values count in full. It MUST pass when that distance is at most the threshold and fail
when it exceeds it, in either direction of comparison, and MUST refuse a non-positive threshold.

#### Scenario: equal distributions have no distance

- GIVEN reference and current data with the same proportions of each value, in any order or
  multiplicity, such as 1, 1, 2, 2 against 1, 2
- WHEN the KS drift check is evaluated with any positive threshold
- THEN the check MUST pass

#### Scenario: a partial shift is measured at the complete jump

- GIVEN reference 1, 1, 2 and current 1, 2, 2
- WHEN the check is evaluated in either direction
- THEN it MUST pass with a threshold just above one third
- AND it MUST fail with a threshold just below one third

#### Scenario: disjoint distributions are at distance one

- GIVEN reference 0, 0 and current 1, 1
- WHEN the check is evaluated with a threshold just below one
- THEN the check MUST fail

#### Scenario: a non-positive threshold is refused

- GIVEN a threshold of zero
- WHEN the KS drift check is created
- THEN creation MUST fail with an error

### Requirement: Integration Facts Have One Owner Per Package

Each package that integrates optional third-party software MUST hold that software's identity,
requirement and capability facts in one registry of its own, and its optional-dependency probes
MUST read that registry. Connector types and their required fields MUST have one owner that I/O
specifications, metadata policy and connector registration all read.

#### Scenario: optional SDK facts stay package-local

- GIVEN an integration needs a package identity, requirement string, capability labels or extra name
- WHEN the integration belongs to data runtime, data quality, orchestration or governance
- THEN the owning package MUST expose exactly one registry for those facts
- AND a lookup of an unregistered integration MUST fail with an error naming it

#### Scenario: connector policy semantics stay single-sourced

- GIVEN a source or sink connector type is supported by data-platform I/O
- WHEN required fields, metadata policy or connector registration are read
- THEN each MUST take the connector type and its field requirements from the one semantic owner
- AND object-store registration MUST register the connector kinds that owner lists

## REMOVED Requirements

### Requirement: Data Platform Support Claims Separate Current Reality From Target Design

**Reason**: Product behaviour restated in `data-platform`.

**Migration**: `Support Claims State Current Or Target Status`.

### Requirement: Quant And ML Capability Uses The Shared Transition Kernel

**Reason**: The subject is the repository's own governance tooling (the transition kernel: capability packs, profiles and transition runs), which this Change retires.

**Migration**: None: the behaviour ends.

### Requirement: Capability Pack Starts From Current Pipeline Lowering Path

**Reason**: The subject is the repository's own governance tooling (the transition kernel: capability packs, profiles and transition runs), which this Change retires.

**Migration**: None: the behaviour ends; the pipeline lowering path stays specified in `pipeline-ir`.

### Requirement: Capability Evidence Is Promotion Boundary

**Reason**: The subject is the repository's own governance tooling (the transition kernel: capability packs, profiles and transition runs), which this Change retires.

**Migration**: None: the behaviour ends.

### Requirement: External Quant Fixture Demonstrates Current Observe/Advise Support

**Reason**: The subject is the repository's own governance tooling (the transition kernel: capability packs, profiles and transition runs), which this Change retires.

**Migration**: None: the behaviour ends.

### Requirement: Capability Pack LTS Reference Surface Is Discoverable

**Reason**: The subject is the repository's own governance tooling (the transition kernel: capability packs, profiles and transition runs), which this Change retires.

**Migration**: None: the behaviour ends.

### Requirement: Quant Data-Platform Profile Preset Stays On Current LTS Semantics

**Reason**: The subject is the repository's own governance tooling (the transition kernel: capability packs, profiles and transition runs), which this Change retires.

**Migration**: None: the behaviour ends.

### Requirement: Quant Data-Platform Profile Proves Current Runtime Plans

**Reason**: The subject is the repository's own governance tooling (the transition kernel: capability packs, profiles and transition runs), which this Change retires.

**Migration**: None: the behaviour ends.

### Requirement: Quant Capability Profiles Stay Current-LTS And Target-Aware

**Reason**: The subject is the repository's own governance tooling (the transition kernel: capability packs, profiles and transition runs), which this Change retires.

**Migration**: None: the behaviour ends.

### Requirement: Capability Packs Project As Governed Subjects

**Reason**: The subject is the repository's own governance tooling (the transition kernel: capability packs, profiles and transition runs), which this Change retires.

**Migration**: None: the behaviour ends.

### Requirement: Data Platform Keeps Frameworks Behind Owned Contracts

**Reason**: Product behaviour restated in `data-platform`.

**Migration**: `Data Quality Engines Stay Optional Behind Built-In Checks`.

### Requirement: Native Hot-Path Proof Pack Preserves Carrier Role Split

**Reason**: The subject is the repository's own governance tooling (the contract records of the retiring contracts package), which this Change retires.

**Migration**: None: the behaviour ends; target roles stay specified by `Quant Target Topology Boundary Reports Contract-Only Support`.

### Requirement: Capability Target Support Uses Contract And Hot Publication Boundaries

**Reason**: The subject is the repository's own governance tooling (the contract records of the retiring contracts package), which this Change retires.

**Migration**: None: the behaviour ends; target roles stay specified by `Quant Target Topology Boundary Reports Contract-Only Support`.

### Requirement: Data Platform Mechanism Roles Are Machine-Readable

**Reason**: The subject is the repository's own governance tooling (the contract records of the retiring contracts package), which this Change retires.

**Migration**: None: the behaviour ends; target roles stay specified by `Quant Target Topology Boundary Reports Contract-Only Support`.

### Requirement: Hot Matrix Publication Evidence Is Machine-Readable

**Reason**: The subject is the repository's own governance tooling (the contract records of the retiring contracts package), which this Change retires.

**Migration**: None: the behaviour ends; target roles stay specified by `Quant Target Topology Boundary Reports Contract-Only Support`.
