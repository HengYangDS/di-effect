# repository-checks Specification

## Purpose

Define what the repository's own check sessions enforce relative to the proof's gates, so that a
change that passes the local checks is not refused by a gate for a rule the repository had silenced.

## Requirements

### Requirement: Local checks do not silence a rule a proof gate enforces

The repository's configuration of a check tool SHALL NOT ignore a rule that a proof gate enforces
with the same tool. A file that the gate refuses for such a rule MUST also be reported by the
repository's own session of that tool.

#### Scenario: An overlong line is reported locally

- **WHEN** a Python line is longer than 100 characters, also inside a string, and the repository's
  lint session runs
- **THEN** it reports the line as too long, as the proof's static gate does
- Acceptance:
  tests/unit/repository/test_repository_checks.py::test_the_repository_lint_reports_an_overlong_line

### Requirement: The proof runs the declared environment setup

The full proof MUST render the repository's declared environment setup, the task both CI pipelines
run before the proof, and MUST fail when that task does not render. A declaration the pipelines
cannot start MUST NOT reach them with a passing proof.

#### Scenario: the declared setup is rendered by the proof

- GIVEN a checkout whose declared environment setup task is present
- WHEN the full proof runs
- THEN it renders that task and reports the gate's outcome from the render's exit code
- Acceptance:
  tests/unit/repository/test_repository_checks.py::test_the_declared_setup_is_the_task_the_pipelines_run

#### Scenario: a setup that cannot render fails the proof

- GIVEN a declared environment setup task that does not render
- WHEN the full proof runs
- THEN that gate MUST fail and the proof MUST NOT report itself as proven
- Acceptance: tests/unit/repository/test_repository_checks.py::test_a_setup_that_cannot_render_fails

### Requirement: The proof runs the DuckLake acceptance

The full proof MUST run the repository's DuckLake acceptance, the two-process write conflict
included, against a catalog and a data directory the check creates itself, and MUST fail when that
acceptance fails.

#### Scenario: the proof runs the acceptance against a catalog it creates

- GIVEN a DuckLake acceptance that runs only when a catalog and a data directory are named
- WHEN the full proof runs
- THEN it creates both, names them to the acceptance, and reports the gate's outcome from the
  acceptance's exit code
- Acceptance:
  tests/unit/repository/test_repository_checks.py::test_the_acceptance_creates_the_catalog_it_runs_against

#### Scenario: a broken write-conflict obligation fails the proof

- GIVEN a DuckLake write path that no longer refuses a conflicting concurrent update
- WHEN the full proof runs
- THEN the acceptance fails and the proof MUST NOT report itself as proven
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_conflict.py::test_a_concurrent_update_of_the_same_rows_is_refused

### Requirement: The dependency audit repairs what a lock can repair and records what it cannot

The proof's dependency audit MUST refuse a finding that any released version fixes, and MUST NOT
accept a recorded entry in its place. A finding that no released version fixes MAY pass through a
record that names its advisory id, the affected package, how the repository reaches it, the
condition that clears it and a review date; the audit MUST fail when the record no longer matches
exactly one finding on its package, when a release fixes its advisory, or when its review date has
passed.

#### Scenario: a finding a release fixes is never recorded

- GIVEN an advisory affects a locked requirement and a later release fixes it
- WHEN the audit judges the repository's records
- THEN the audit MUST fail and MUST NOT accept a record that carries that advisory, and the
  requirement MUST be repaired in the lock
- Acceptance:
  tests/unit/repository/test_audit_policy.py::test_a_finding_a_release_fixes_is_never_recorded,
  tests/unit/repository/test_audit_policy.py::test_the_session_hides_every_recorded_id_and_refuses_a_fixed_one,
  tests/unit/repository/test_audit_policy.py::test_a_report_without_fix_versions_is_refused

#### Scenario: an unpatched advisory passes only while its record matches

- GIVEN an advisory affects a locked requirement and no released version fixes it
- WHEN a record names exactly its ids on that package, on or before the record's review date
- THEN the audit passes with the record applied, and it MUST fail once the ids stop matching or the
  review date has passed
- Acceptance:
  tests/unit/repository/test_audit_policy.py::test_an_unpatched_record_applies_only_while_it_matches,
  tests/unit/repository/test_audit_policy.py::test_an_unpatched_record_covers_one_finding_on_its_own_package,
  tests/unit/repository/test_audit_policy.py::test_the_session_hides_every_recorded_id_and_refuses_a_fixed_one

### Requirement: The proof runs the service tests

The full proof MUST run the repository's service tests against the Compose stacks they start by
running the `services` Nox session over its default paths, and MUST fail when the session
fails.

#### Scenario: the proof declares and runs the service tests

- GIVEN the repository profile that declares the proof's gates
- WHEN the full proof runs
- THEN it MUST run the `services-acceptance` gate, whose command is the `services` Nox session
  with the online network policy and the 1800-second timeout, and the gate MUST be one of the
  proof's gates
- Acceptance:
  tests/unit/repository/test_proof_gates.py::test_the_proof_runs_the_service_tests
