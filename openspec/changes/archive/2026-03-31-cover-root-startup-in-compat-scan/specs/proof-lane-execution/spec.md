# Spec

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Full Policy Mode Reuses Safe Read-Only Acceleration

The repository MUST limit bounded read-only parallelism, cache-backed env overrides, and equivalent
repo-backed discovery or single-pass read accelerators in `python -m scripts.run.run_policy --mode full`
to optimizations that preserve repo-wide proof scope.

#### Scenario: full mode keeps tracked repo-root startup hooks inside compat-import scope

- GIVEN [`scripts/checks/check_compat_imports.py`](../../../../../scripts/checks/check_compat_imports.py)
  runs inside `python -m scripts.run.run_policy --mode full`
- AND tracked repo-root startup hooks such as `repo_startup.py`, `repo_path_bootstrap.py`,
  `conftest.py`, or `sitecustomize.py` exist outside package source roots
- WHEN the checker resolves the compat-import surface through its configured extra paths
- THEN those startup hooks MUST remain inside the default compat-import scan scope
- AND the checker MUST preserve the same hint-gated analysis and existing violation behavior for
  that expanded surface
