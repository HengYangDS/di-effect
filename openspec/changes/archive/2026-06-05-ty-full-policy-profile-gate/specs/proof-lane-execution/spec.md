# Delta for Proof Lane Execution

---

## MODIFIED Requirements

### Requirement: Full Policy Publication Lanes Share The Cached Full Profile

Protected publication and CI policy lanes MUST invoke full policy through one repository-owned
cached full profile that preserves full-scope semantics.

#### Scenario: full cached policy keeps Python type checkers full-scope

- GIVEN the `full-cached` policy profile is resolved
- WHEN `di-effect policy run --profile full-cached --list --json` materializes Python quality steps
- THEN `Check mypy` and `Check ty` MUST run from full-scope commands without changed-file target
  arguments
- AND those type-checker gates MUST remain selected even when changed files are not resolved

### Requirement: Changed-Scope Policy Lanes Share The Cached Fast Profile

Fast and local changed-scope policy lanes MUST invoke policy through one repository-owned cached
fast profile that preserves changed-scope semantics. Hosted policy jobs MUST use the selected cached
policy profile as the single authority for Python/public-private governance checks and MUST NOT run
a duplicate CI-local shell-maintained governance gate after that profile completes.

#### Scenario: cached fast profile inherits shared policy cache environment

- GIVEN the `fast-cached` policy profile is resolved
- WHEN profile defaults and process environment overrides are materialized
- THEN the profile MUST inherit `policy-cache-enabled`
- AND docs, mypy, ty, CLI, and Mermaid policy defaults MUST remain changed-scope compatible

#### Scenario: cached fast profile keeps ty changed-scope targeted

- GIVEN the `fast-cached` policy profile is resolved with a diff or working-tree changed scope
- WHEN Python quality steps are materialized
- THEN `Check ty` MUST target changed package Python files instead of running a full-scope ty
  command
- AND the ty step MUST be omitted when the changed scope contains no package Python targets
