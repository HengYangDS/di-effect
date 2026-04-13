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

#### Scenario: full mode reuses single-pass py36 compatibility analysis without narrowing scope

- GIVEN `check_py36_compat.py` runs inside `python -m scripts.run.run_policy --mode full`
- WHEN the checker parses each file with Python 3.6 syntax rules once and derives compatibility
  findings from consolidated tree analysis
- THEN it MAY reuse those accelerators
- AND it MUST still evaluate every file in the configured py36 compatibility surface

#### Scenario: full mode reuses hint-gated compat import analysis without narrowing scope

- GIVEN `check_compat_imports.py` runs inside `python -m scripts.run.run_policy --mode full`
- WHEN the checker skips files that lack compat-policy text hints, derives import and attribute
  violations from one main tree walk, and resolves inline `-c` payloads only when source text can
  contain them
- THEN it MAY reuse those accelerators
- AND it MUST still evaluate every file in the configured compat-import surface and preserve the
  existing violation set

#### Scenario: full mode reuses cached MCP render-contract composition without narrowing scope

- GIVEN `check_mcp_render_contract.py` runs inside `python -m scripts.run.run_policy --mode full`
- WHEN the checker reuses one per-invocation render context with cached base-template,
  component-resource, profile-overlay, and merged-profile payloads plus preloaded target rules
- THEN it MAY reuse those accelerators
- AND it MUST still validate every configured catalog component, contract profile, and local-client
  adaptation outcome
- AND it MUST preserve the existing MCP render-contract finding set
