# Runtime Boundary Loading Specification Delta

______________________________________________________________________

## ADDED Requirements

### Requirement: Repo Runtime Scripts Delegate Through Package-Owned Canonical Surfaces

Repo runtime and proof entrypoints that need reusable behavior MUST load that behavior from
package-owned canonical surfaces under `di_effect_tooling.repo` instead of importing other scripts
as shared library modules.

#### Scenario: script entrypoint needs shared runtime logic

- GIVEN a script under `scripts/maintenance/`, `scripts/run/`, or `scripts/generate/` needs
  reusable runtime or proof logic
- WHEN maintainers factor that behavior for reuse
- THEN the canonical implementation MUST live under `di_effect_tooling.repo`
- AND the script entrypoint MUST delegate to that package-owned surface instead of another script

#### Scenario: direct script execution remains valid after canonicalization

- GIVEN an operator runs one touched entrypoint through `python scripts/...`
- WHEN the entrypoint initializes its repo-local import context
- THEN it MUST bootstrap before any repo-local script imports that still require that context
- AND the delegated package-owned runtime behavior MUST remain executable through the direct script
  path
