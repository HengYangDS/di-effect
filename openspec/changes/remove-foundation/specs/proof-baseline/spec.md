# Delta for proof-baseline

---

## MODIFIED Requirements

### Requirement: Python Runtime Import Governance Retires Foundation Wrappers

Repo-local Python runtime proof gates MUST reject the retired `di_effect_foundation` namespace and
MUST allow Python 3.12 stdlib APIs and explicitly declared third-party dependencies to be imported
directly by their owning packages.

#### Scenario: retired foundation imports fail

- GIVEN a governed Python source imports `di_effect_foundation` or any submodule below it
- WHEN the portability import proof gate evaluates governed Python sources
- THEN the proof baseline MUST fail that source
- AND the guidance MUST direct maintainers to Python 3.12 stdlib APIs or canonical package modules

#### Scenario: retired foundation source trees fail

- GIVEN any package source root contains a `di_effect_foundation` package directory
- WHEN the portability module-boundary proof evaluates repository package roots
- THEN the proof baseline MUST fail that source tree
- AND the package MUST NOT be treated as an allowed compatibility owner

#### Scenario: retired package directories do not enter type-check target authority

- GIVEN a deleted package leaves an empty or untracked directory under `packages/`
- WHEN tooling list synchronization materializes full-repo mypy targets
- THEN the target list MUST derive from tracked package metadata rather than `packages/*/src`
  filesystem globbing
- AND retired local directories MUST NOT become type-check authority by their physical presence

#### Scenario: direct dependency ownership replaces wrapper ownership

- GIVEN a package imports `attrs` or another third-party runtime directly
- WHEN package dependency proof evaluates package metadata
- THEN that package MUST declare the dependency directly
- AND no Python runtime wrapper package MAY own the dependency on its behalf

## REMOVED Requirements

### Requirement: Compat capability raw-import bans derive from the authority catalog

Removed because the authority catalog no longer owns raw-provider bans for a compatibility package.
Direct third-party imports are valid when the importing package declares the dependency.

#### Scenario: removed raw-import ban derivation

- GIVEN Python runtime import policy loads an empty portability authority catalog
- WHEN governed package code imports `attrs` directly
- THEN the proof baseline MUST NOT fail the import solely because it is raw
- AND dependency proof MUST verify the importing package declares `attrs`

### Requirement: Stdlib same-name shim bans derive from the authority catalog

Removed because same-name stdlib shim governance no longer exists after the Python 3.12 runtime
floor. Stdlib imports are canonical.

#### Scenario: removed stdlib shim ban derivation

- GIVEN governed code imports a Python 3.12 stdlib module directly
- WHEN portability import proof evaluates the source
- THEN the proof baseline MUST NOT require a same-name shim authority
- AND retired `di_effect_foundation` imports MUST still fail

### Requirement: Typing backport governance derives from python-version compatibility policy

Removed because Python 3.12 is the active runtime floor and the compatibility policy no longer owns
typing backport routing.

#### Scenario: removed typing backport derivation

- GIVEN portability import policy derives defaults from the authority catalog
- WHEN no typing backport authority exists
- THEN the proof baseline MUST expose no required typing-backport dependency
- AND no wrapper module may be retained just to preserve historical typing policy

### Requirement: Archive preservation helpers use foundation attrs

Removed because archive preservation helpers now use direct `attrs` imports with explicit
dependencies. The foundation namespace is retired even for helper surfaces.

#### Scenario: removed foundation attrs helper rule

- GIVEN archive or preservation helpers define immutable value objects
- WHEN proof-baseline policy scans active helper sources
- THEN direct `attrs` imports with package-local dependency declarations MUST be valid
- AND imports from `di_effect_foundation.runtime.attrs` MUST fail as retired namespace usage
