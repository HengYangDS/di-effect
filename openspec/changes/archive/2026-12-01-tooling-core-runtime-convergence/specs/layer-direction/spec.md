## ADDED Requirements

### Requirement: Import Direction Follows Declared Contracts

`Layer` MUST name only the semantic layers inside `di-effect-core`. Static imports between packages,
and between the core layers, MUST follow import contracts declared in the repository, and an import
outside them MUST fail the static check. A package MUST NOT import a package that this repository
has retired.

#### Scenario: Core semantic layers remain explicit

- GIVEN a dependency rule inside `di-effect-core`
- WHEN maintainers evaluate layer direction
- THEN the rule MUST use the accepted Layer 0-4 semantic model, with its rationale in DR-0002
- AND package or tool surfaces MUST NOT redefine those semantic layers

#### Scenario: an undeclared package import fails

- GIVEN a module in one package imports another internal package
- WHEN no declared import contract allows that edge
- THEN the static check MUST fail and name the importing module and the imported package

#### Scenario: an import of a retired package fails

- GIVEN a module imports a package that this repository has retired
- WHEN the static check runs
- THEN the check MUST fail and name the import

## MODIFIED Requirements

### Requirement: Governed Runtime Capabilities Use Canonical Owners Directly

Layer-direction governance MUST keep removed compatibility namespaces absent from active package
sources, public imports, and README examples while routing runtime ownership to Python stdlib,
direct third-party dependencies, or concrete `di_effect_*` package modules.

#### Scenario: governed surface reuses the canonical owner directly

- GIVEN a governed runtime capability is owned by a concrete module such as
  `di_effect_core.runtime.maps.backend`, or by the standard library such as `asyncio.to_thread`,
  which runs a synchronous provider of the asynchronous injector in a worker thread
- WHEN another governed package, script, tool, or example surface needs that capability
- THEN it MUST call the canonical owner surface directly
- AND it MUST NOT add a second shared passthrough wrapper that only forwards parameters unchanged

#### Scenario: governed package metadata declares direct dependencies

- GIVEN a governed package imports a third-party runtime dependency directly
- WHEN package dependency proof evaluates package metadata
- THEN that package MUST declare the raw provider dependency directly
- AND no retired forwarding package MAY own the dependency on its behalf

#### Scenario: same-module wrapper chains still resolve to the canonical authority

- GIVEN one repo-local module defines a passthrough wrapper that calls another wrapper in the same
  module
- AND the chain ultimately resolves to a governed canonical runtime authority
- WHEN repository validation evaluates that module
- THEN each wrapper in the chain MUST be treated as targeting the same canonical authority
- AND any retained alias in that chain MUST remain explicit in the tracked exception allowlist

#### Scenario: removed compatibility namespaces remain absent

- GIVEN Python 3.12 is the runtime floor
- WHEN maintainers add package sources, public imports, or README examples
- THEN removed compatibility namespaces MUST remain absent
- AND runtime ownership MUST stay with Python stdlib, direct third-party dependencies, or concrete
  `di_effect_*` package modules

## REMOVED Requirements

### Requirement: Layer Terminology Stays Core-Semantic

**Reason**: Product behaviour restated in `layer-direction`.

**Migration**: `Import Direction Follows Declared Contracts`.

### Requirement: Compatibility Wrapper Surfaces Preserve Stable Exports

**Reason**: The subject is the repository's own governance tooling (compatibility exports of the tooling command plane), which this Change retires.

**Migration**: None: the behaviour ends.
