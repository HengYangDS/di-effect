## ADDED Requirements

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
- Acceptance: tests/unit/repository/test_audit_policy.py::test_a_finding_a_release_fixes_is_never_recorded, tests/unit/repository/test_audit_policy.py::test_the_session_hides_every_recorded_id_and_refuses_a_fixed_one, tests/unit/repository/test_audit_policy.py::test_a_report_without_fix_versions_is_refused

#### Scenario: an unpatched advisory passes only while its record matches

- GIVEN an advisory affects a locked requirement and no released version fixes it
- WHEN a record names exactly its ids on that package, on or before the record's review date
- THEN the audit passes with the record applied, and it MUST fail once the ids stop matching or the
  review date has passed
- Acceptance: tests/unit/repository/test_audit_policy.py::test_an_unpatched_record_applies_only_while_it_matches, tests/unit/repository/test_audit_policy.py::test_an_unpatched_record_covers_one_finding_on_its_own_package, tests/unit/repository/test_audit_policy.py::test_the_session_hides_every_recorded_id_and_refuses_a_fixed_one
