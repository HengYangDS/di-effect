# Spec

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Compat Import Governance Derives From Canonical Authority Policies

Repo-local compat import proof gates MUST derive governed raw-import bans and typing-backport
constraints from the canonical authority policies that own those decisions, rather than from a
second parallel compat-import policy catalog.

#### Scenario: compat capability raw-import bans derive from the authority catalog

- GIVEN a `compat` authority declares canonical ownership for one compatibility capability plus the
  raw runtime, stdlib, stdlib-symbol, backport, or script-TOML imports that must stay banned
- WHEN the compat import proof gate evaluates governed Python sources
- THEN the proof baseline MUST derive those bans directly from the compatibility authority catalog
- AND direct raw imports of those governed providers MUST fail without a second compat-import policy
  file

#### Scenario: stdlib same-name shim bans derive from the authority catalog

- GIVEN a `stdlib_same_name` authority records one canonical stdlib module that MUST NOT grow a
  same-name `di_effect_compat` shim
- WHEN the compat import proof gate evaluates the repository
- THEN the proof baseline MUST fail any governed `di_effect_compat.<module>` shim import or module
  definition for that module
- AND the ban MUST be derived from the authority catalog rather than a duplicate shim registry

#### Scenario: typing backport governance derives from python-version compatibility policy

- GIVEN python-version compatibility policy declares the canonical typing backport module, the
  disallowed stdlib typing symbols, and the required runtime dependency
- WHEN the compat import proof gate evaluates governed Python sources and package metadata
- THEN imports of those governed symbols from `typing` MUST fail
- AND packages that import the canonical typing backport module MUST declare the configured runtime
  dependency
