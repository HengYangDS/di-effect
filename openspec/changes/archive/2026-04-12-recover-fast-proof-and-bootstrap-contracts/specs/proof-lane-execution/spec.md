# Delta for proof-lane-execution

______________________________________________________________________

## ADDED Requirements

### Requirement: Direct Fast Test Entry Points Avoid Windows Path-Length Inflation

The repository MUST keep direct fast-test entrypoints executable on Windows by avoiding repo-local
pytest temp-root inflation when no explicit `--basetemp` is requested.

#### Scenario: direct fast tests on Windows defer default temp-root selection

- GIVEN `python -m scripts.run.run_tests --fast` runs on Windows
- AND the operator did not pass an explicit `--basetemp` argument
- WHEN the entrypoint constructs the delegated pytest argv
- THEN it MUST NOT inject one long repo-local `var/...` basetemp path into that command
- AND it MUST defer temp-root selection to pytest or tracked conftest defaults so path-length
  regressions do not block proof execution

### Requirement: Fast Proof Refactors Preserve Compatibility Helper Surfaces

Fast proof and policy entrypoints MUST preserve supported compatibility helper names and structured
report contracts when maintainers narrow internal helper implementations.

#### Scenario: governed proof callers keep compatibility helpers and report payloads

- GIVEN targeted proof or policy tests import governed helper names from script entrypoints or
  assert the canonical structured report payload shape
- WHEN maintainers extract helpers or replace ad-hoc error output with structured reports
- THEN the supported helper names and report contract MUST remain available to those proof callers
- AND proof repairs MUST NOT require tests to retarget unrelated deeper private implementation
  paths
