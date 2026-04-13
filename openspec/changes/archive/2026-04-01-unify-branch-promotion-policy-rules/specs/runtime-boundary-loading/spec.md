# Spec

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Repo Runtime Scripts Delegate Through Package-Owned Canonical Surfaces

Repo runtime, proof, and hook entrypoints that need reusable behavior MUST load that behavior from
package-owned canonical surfaces under `di_effect_tooling.repo` instead of importing other scripts
as shared library modules or re-implementing duplicated policy logic inline.

#### Scenario: script entrypoint needs shared runtime logic

- GIVEN a script under [`scripts/maintenance/`](../../../../../scripts/maintenance/),
  [`scripts/run/`](../../../../../scripts/run/), or
  [`scripts/generate/`](../../../../../scripts/generate/) needs reusable runtime or proof logic
- WHEN maintainers factor that behavior for reuse
- THEN the canonical implementation MUST live under `di_effect_tooling.repo`
- AND the script entrypoint MUST delegate to that package-owned surface instead of another script

#### Scenario: direct script execution remains valid after canonicalization

- GIVEN an operator runs one touched entrypoint through `python scripts/...`
- WHEN the entrypoint initializes its repo-local import context
- THEN it MUST bootstrap before any repo-local script imports that still require that context
- AND the delegated package-owned runtime behavior MUST remain executable through the direct script
  path

#### Scenario: hook entrypoint loads shared branch-promotion logic from the active worktree

- GIVEN one git hook entrypoint needs reusable branch-promotion rule evaluation
- WHEN the hook resolves that canonical helper
- THEN the implementation MUST live under `di_effect_tooling.repo`
- AND the hook-side loader MUST resolve that helper from the active worktree instead of keeping a
  duplicated inline evaluator inside the hook file
