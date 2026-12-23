## ADDED Requirements

### Requirement: A Claim Is Stored Once

A dataset's claims SHALL be kept in one append-only table, each under its claim id with the times at
which it first arrived and became known. Appending a stored claim again MUST write nothing, also
when two processes append it at once, and a stored id with other content MUST be refused. Reading a
range of valid time MUST return every claim of the keys in it, corrections included.

#### Scenario: Claims are read back as they were built

- **WHEN** vendor claims and a correction without a valid time are appended and their day is read
- **THEN** every field is equal to the claim that was appended, and another day's claims are absent
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_claims.py::test_a_day_is_read_back_with_its_corrections

#### Scenario: Landing again adds nothing

- **WHEN** the same claims are appended again with later arrival times
- **THEN** no row is added and the first times are kept
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_claims.py::test_a_claim_that_arrives_again_keeps_its_first_times

#### Scenario: A stored id with other content is refused

- **WHEN** a claim is appended whose id is stored with another payload, alone or beside new claims
- **THEN** the call fails naming the id, and no claim of the call is stored
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_claims.py::test_a_stored_id_with_other_content_is_refused

#### Scenario: Two landings at once store a claim once

- **WHEN** two processes append the same claims and both have staged them before either commits
- **THEN** each claim is stored once
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_claims.py::test_two_landings_at_once_store_each_claim_once

### Requirement: A Published Value Commits With Its Verdict

A publication SHALL let its caller write the published values in the transaction of their verdicts.
When that write fails, no verdict MUST be stored; when the verdicts were already published, the write
MUST NOT run. The daily two-source job SHALL publish each admitted day this way, SHALL publish nothing
for a blocked or unchanged day, and SHALL fail naming every blocked day.

#### Scenario: A failed write leaves no verdict

- **WHEN** the values' write raises, or the same compare is published a second time
- **THEN** in the first case neither verdict nor evidence is stored, and in the second the write is
  not called
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_failed_write_leaves_no_verdict,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_repeated_publication_does_not_write_again

#### Scenario: The sample day is blocked, corrected and published

- **WHEN** the job runs on the sample day, a correction is appended, and it runs again
- **THEN** the first run fails naming the day and stores no value, and the second stores each key's
  value with the id of its verdict
- **AND** a third run adds no snapshot
- Acceptance:
  tests/integration/examples/test_daily_compare_job.py::test_the_sample_day_is_blocked_corrected_and_published

#### Scenario: A later delivery appends a revision

- **WHEN** both vendors deliver a new value for a published key
- **THEN** the next run appends a value and a verdict that supersedes the first, and both values stay
  readable
- Acceptance:
  tests/integration/examples/test_daily_compare_job.py::test_a_later_delivery_appends_a_revision

#### Scenario: A blocked day does not hold back another

- **WHEN** one day's vendors differ and another day's agree
- **THEN** the job publishes the second day and fails naming only the first
- Acceptance:
  tests/integration/examples/test_daily_compare_job.py::test_a_blocked_day_does_not_hold_back_another
