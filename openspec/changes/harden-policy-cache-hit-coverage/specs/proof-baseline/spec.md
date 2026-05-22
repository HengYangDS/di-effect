# Delta for proof-baseline

---

## ADDED Requirements

### Requirement: Python Quality Cache Preflight Matches Tool Target Semantics

Python quality proof lanes MUST use the same cacheable target semantics in policy preflight that
their canonical CLI runtimes use during execution.

#### Scenario: pydoclint directory targets cache as concrete file batches

- GIVEN `pydoclint` receives a default or explicit directory target that resolves to Python files
- WHEN the command runs with scoped cache enabled
- THEN the cache key MUST be based on the concrete Python file batch
- AND policy preflight MUST be able to skip the process on a subsequent run when that file-batch
  fingerprint is fresh

#### Scenario: mypy full-config runs cache only when config files define concrete scope

- GIVEN `mypy` runs without explicit target paths
- AND `[tool.mypy].files` resolves to concrete Python files
- WHEN the command succeeds with scoped cache enabled
- THEN the run MUST save a dedicated full-config cache entry
- AND a subsequent policy preflight run MAY skip process startup only when the full-config
  fingerprint is fresh

#### Scenario: explicit target selector misses do not widen to default cache hits

- GIVEN a Python quality command uses an explicit target selector such as `--targets-file`
- AND that selector cannot be resolved
- WHEN policy preflight evaluates the step
- THEN the step MUST be treated as a cache miss
- AND preflight MUST NOT fall back to default targets or full-config cache entries
