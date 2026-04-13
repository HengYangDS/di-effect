# Spec

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Full Policy Mode Reuses Safe Read-Only Acceleration

The repository MUST limit bounded read-only parallelism, cache-backed env overrides, and equivalent
repo-backed discovery or single-pass read accelerators in `python -m scripts.run.run_policy --mode full` to optimizations that preserve repo-wide proof scope.

#### Scenario: full mode batches read-only steps in parallel

- GIVEN `python -m scripts.run.run_policy --mode full`
- AND a policy group contains read-only steps that do not mutate shared state
- WHEN the runtime builds the execution batch
- THEN it MAY execute those steps in bounded parallel workers
- AND the retained timing evidence MUST still represent the same full-scan proof surface

#### Scenario: full mode reuses cache-backed overrides without changing coverage

- GIVEN a read-only full-mode step has a cache-backed environment override that is already accepted
  for faster lanes
- WHEN that override is marked safe for full-mode reuse
- THEN `run_policy --mode full` MAY apply the same override
- AND the step MUST still verify the full repository scope rather than a changed-only subset

#### Scenario: full mode reuses repo-backed import-boundary discovery without narrowing scope

- GIVEN `check_import_boundary_contracts.py` runs inside `python -m scripts.run.run_policy --mode full`
- WHEN the checker resolves candidate files through repo-backed listing and derives both violation
  classes from one parse pass per file
- THEN it MAY reuse those accelerators
- AND it MUST still scan every Python file under the configured import-boundary roots

### Requirement: Policy Runtime Propagates Resolved Changed Scope to Nested Checks

The repository MUST propagate the exact changed-only scope resolved by `run_policy` to nested checks
that consume the shared changed-files manifest contract, whether they resolve that scope through
`git_changed_files(root, base=None, head=None)` or through the manifest env itself, and MUST clear
inherited manifest scope when the active policy run requires repo-wide validation.

#### Scenario: changed-only policy run materializes its resolved scope for nested checks

- GIVEN `python -m scripts.run.run_policy --mode fast --changed-only` resolves a concrete changed
  file list
- WHEN the runtime launches nested checks that call `git_changed_files(root, base=None, head=None)`
- THEN the runtime MUST write the resolved changed-file list to a manifest
- AND it MUST point `DI_EFFECT_CHANGED_FILES_MANIFEST` at that manifest for downstream steps
- AND nested checks MUST evaluate the same changed scope as the parent policy run

#### Scenario: import-boundary check narrows to manifest-listed boundary files

- GIVEN `python -m scripts.run.run_policy --mode fast --changed-only` materializes
  `DI_EFFECT_CHANGED_FILES_MANIFEST`
- AND `check_import_boundary_contracts.py` runs without explicit file arguments
- WHEN the checker resolves its boundary candidates
- THEN it MUST restrict analysis to manifest-listed Python files under the configured scan roots
- AND it MUST ignore untouched boundary files outside that manifest scope

#### Scenario: full policy run clears inherited manifest scope

- GIVEN a parent shell already exports `DI_EFFECT_CHANGED_FILES_MANIFEST`
- AND `python -m scripts.run.run_policy --mode full` requires repo-wide validation
- WHEN the runtime launches nested checks
- THEN it MUST clear the inherited manifest env for those downstream steps
- AND nested checks MUST retain repo-wide validation semantics rather than reusing stale
  changed-only scope
