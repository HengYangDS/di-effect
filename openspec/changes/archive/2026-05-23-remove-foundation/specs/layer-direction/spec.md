# Delta for layer-direction

---

## MODIFIED Requirements

### Requirement: Governed Runtime Capabilities Use Canonical Owners Directly

Governed runtime capabilities MUST bind to one canonical owner and MUST call that owner surface
directly instead of introducing second shared passthrough wrappers.

#### Scenario: governed surface reuses the canonical owner directly

- GIVEN a governed runtime capability is owned by a concrete module such as
  `di_effect_core.runtime.maps.backend` or `di_effect_core.concurrency.asyncio.to_thread`
- WHEN another governed package, script, tool, or example surface needs that capability
- THEN it MUST call the canonical owner surface directly
- AND it MUST NOT add a second shared passthrough wrapper that only forwards parameters unchanged

#### Scenario: governed package metadata declares direct dependencies

- GIVEN a governed package imports a third-party runtime dependency directly
- WHEN package dependency proof evaluates package metadata
- THEN that package MUST declare the raw provider dependency directly
- AND no retired compatibility package MAY own the dependency on its behalf

#### Scenario: same-module wrapper chains still resolve to the canonical authority

- GIVEN one repo-local module defines a passthrough wrapper that calls another wrapper in the same
  module
- AND the chain ultimately resolves to a governed canonical runtime authority
- WHEN repository validation evaluates that module
- THEN each wrapper in the chain MUST be treated as targeting the same canonical authority
- AND any retained alias in that chain MUST remain explicit in the tracked exception allowlist

#### Scenario: retired foundation namespace remains absent

- GIVEN Python 3.12 is the runtime floor
- WHEN maintainers add package sources, public imports, or README examples
- THEN the `di_effect_foundation` namespace MUST remain absent
- AND runtime ownership MUST stay with Python stdlib, direct third-party dependencies, or concrete
  `di_effect_*` package modules

## REMOVED Requirements

### Requirement: Governed package metadata reuses the canonical owner package

Removed because Python 3.12 runtime ownership no longer uses a canonical compatibility owner package
for raw provider dependencies. Governed packages now declare the third-party dependencies they
import directly.

#### Scenario: removed compatibility-owner metadata rule

- GIVEN package metadata is evaluated after `di-effect-foundation` retirement
- WHEN a package imports a third-party runtime dependency
- THEN the old canonical-owner package rule MUST NOT apply
- AND the package-local dependency declaration rule MUST apply instead

### Requirement: Explicit exception kinds remain tracked and single-valued

Removed because the compatibility exception channel was deleted with the foundation wrapper layer.
The active boundary is the Python 3.12 runtime floor plus retired-namespace absence, not per-wrapper
exception kinds.

#### Scenario: removed compatibility exception kinds

- GIVEN runtime portability policy is evaluated after wrapper retirement
- WHEN maintainers remove compatibility exception metadata
- THEN live specs MUST NOT require those exception kinds to remain tracked
- AND retired namespace checks MUST enforce the boundary instead

### Requirement: Compat package README mirrors the portability authority

Removed because there is no active compat package README after `di-effect-foundation` deletion. The
portability authority policy is now an empty wrapper catalog plus retired-namespace checks.

#### Scenario: removed compat README mirror

- GIVEN `packages/di-effect-foundation` is absent
- WHEN documentation and package policy are evaluated
- THEN no compat README mirror is required
- AND active docs MUST point to stdlib, direct dependencies, or concrete package modules
