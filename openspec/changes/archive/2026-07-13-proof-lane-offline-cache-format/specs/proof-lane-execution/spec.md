# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Offline Pre-Commit Cache Admission

The local CI pipeline MUST provide an opt-in offline mode that reads `.pre-commit-config.yaml`,
verifies each required remote pre-commit repository revision and dependency-specific cache entry
from the local pre-commit store without creating or updating that store, and blocks hook execution
when any required entry is absent.

- Structural relocation only: both scenario headings retain their existing titles while moving ahead
  of the reference definitions.
- FROM Scenario: offline cache is incomplete
- TO Scenario: offline cache is incomplete
- FROM Scenario: offline cache is complete
- TO Scenario: offline cache is complete

#### Scenario: offline cache is incomplete

- GIVEN an operator runs `di-effect ci pipeline --offline`
- AND one remote repository or dependency-specific cache entry declared by `.pre-commit-config.yaml`
  is absent from the local pre-commit store
- WHEN the pipeline performs offline admission
- THEN it MUST emit a structured result with state `offline_precommit_cache_missing`
- AND it MUST return a nonzero result before selected hook stages execute
- AND it MUST identify the missing repository, revision, and additional dependencies

#### Scenario: offline cache is complete

- GIVEN an operator runs `di-effect ci pipeline --offline`
- AND every remote repository and dependency-specific cache entry declared by
  `.pre-commit-config.yaml` exists locally
- WHEN the pipeline performs offline admission
- THEN it MUST continue to the configured local CI stages
- AND child Git commands MUST be restricted to the file protocol
- AND the default pipeline invocation without `--offline` MUST retain its existing behavior
