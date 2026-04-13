# Delta for proof-baseline

______________________________________________________________________

## ADDED Requirements

### Requirement: Semantic Identifier Review Enforces Compatibility Shim Retirement Metadata

The semantic identifier review gate MUST fail compatibility-surface naming exceptions that lose
canonical retirement metadata or active change linkage.

#### Scenario: linked active change is missing

- GIVEN a compatibility-surface exception remains in semantic identifier review policy
- WHEN the referenced `change_slug` no longer exists under `openspec/changes/`
- THEN the semantic identifier review gate MUST fail
- AND maintainers MUST restore or replace the active retirement change before the shim stays allowed

#### Scenario: public notice drifts from retirement metadata

- GIVEN a compatibility-surface exception declares a legacy import, canonical import, and sunset
- WHEN the referenced migration notice omits any of those fragments
- THEN the semantic identifier review gate MUST fail
- AND the shim MUST not continue as an approved naming exception

#### Scenario: deprecated compatibility import reappears outside the semantic allowlist

- GIVEN a compatibility-surface row records the deprecated legacy module plus any temporary
  `allowed_legacy_import_paths`
- WHEN docs, examples, or Python source surfaces import that legacy module from a path outside the
  allowlist
- THEN the public import contract gate MUST fail
- AND the failure MUST recommend the canonical module import instead

#### Scenario: allowlisted legacy-import path becomes stale

- GIVEN a compatibility-surface row still carries an `allowed_legacy_import_paths` entry
- WHEN that allowlisted path no longer imports the legacy compatibility module
- THEN the public import contract gate MUST fail
- AND maintainers MUST delete the stale allowlist entry instead of preserving dead exception state
