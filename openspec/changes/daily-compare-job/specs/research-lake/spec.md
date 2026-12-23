## ADDED Requirements

### Requirement: A Claim Is Stored Once

A dataset's claims SHALL be kept in one append-only table, each under its claim id with the times at
which it first arrived and became known. Appending a stored claim again MUST write nothing, also
when two processes append it at once, and a stored id with other content MUST be refused. Reading
keys MUST return every claim of those keys, corrections included, and every revocation of one of
those claims, as the table stood at the given snapshot.

#### Scenario: Claims are read back as they were built

- **WHEN** vendor claims and a correction without a valid time are appended and their keys are read
- **THEN** every field is equal to the claim that was appended, and the claims of other keys are
  absent
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_claims.py::test_the_claims_of_the_keys_are_read_back_as_they_were_built

#### Scenario: A revocation under another key is read

- **WHEN** a revocation stands under another key than the claim it cancels, and that claim's key is
  read
- **THEN** the revocation is returned with the claim
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_claims.py::test_a_revocation_under_another_key_is_read_with_the_claim_it_cancels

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

#### Scenario: A pinned read does not see a later claim

- **WHEN** claims are appended after a snapshot and the keys and claims are read at that snapshot
- **THEN** only the earlier keys and claims are returned
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_claims.py::test_a_pinned_read_does_not_see_a_later_claim

### Requirement: A Published Value Commits With Its Verdict

A publication SHALL let its caller write the published values in the transaction of their verdicts.
When that write fails, no verdict MUST be stored; when the verdicts were already published, the write
MUST NOT run.

#### Scenario: A failed write leaves no verdict

- **WHEN** the values' write raises, or the same compare is published a second time
- **THEN** in the first case neither verdict nor evidence is stored, and in the second the write is
  not called
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_failed_write_leaves_no_verdict,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_repeated_publication_does_not_write_again,
  tests/integration/examples/test_daily_compare_job.py::test_a_value_that_cannot_be_written_leaves_no_verdict

### Requirement: The Daily Compare Publishes Each Admitted Day

The daily two-source job SHALL compare each trading day that the claims' keys name, and publish the
winner's values of an admitted day that changed, each with its verdict. A day that is unchanged MUST
write nothing. A day that is blocked, withdraws a published key or raises an error MUST publish
nothing and MUST NOT hold back another day, and the job then fails naming each such day with its
reasons. A value that its column would round MUST be refused.

#### Scenario: The sample day is blocked, corrected and published

- **WHEN** the job runs on the sample day, a correction is appended, and it runs again
- **THEN** the first run fails naming the day and stores no value, and the second stores each key's
  value with the id of its verdict
- **AND** a third run adds no snapshot
- Acceptance:
  tests/integration/examples/test_daily_compare_job.py::test_the_sample_day_is_blocked_corrected_and_published,
  tests/integration/examples/test_daily_compare_job.py::test_dagster_runs_both_steps

#### Scenario: A change appends a revision

- **WHEN** both vendors deliver a new value for a published key, or the arbitration rule or the
  contract has a new version
- **THEN** the next run appends the value once more with a verdict that supersedes the last, and
  earlier values stay readable
- Acceptance:
  tests/integration/examples/test_daily_compare_job.py::test_a_later_delivery_appends_a_revision,
  tests/integration/examples/test_daily_compare_job.py::test_another_rule_or_contract_version_publishes_once_more

#### Scenario: The winner's value is published

- **WHEN** the vendors differ within the threshold and the rule names one of them
- **THEN** the stored value and source are that vendor's
- Acceptance:
  tests/integration/examples/test_daily_compare_job.py::test_the_value_is_the_winners

#### Scenario: A day that is not admitted does not hold back another

- **WHEN** one day's vendors differ, another day's value has more digits than its column, and a third
  day's vendors agree
- **THEN** the job publishes the third day and reports the first as blocked and the second as an error
- Acceptance:
  tests/integration/examples/test_daily_compare_job.py::test_a_day_that_fails_or_is_blocked_does_not_hold_back_another

#### Scenario: A withdrawn key blocks its day

- **WHEN** both vendors delete a published key
- **THEN** the day is blocked naming the key, and the published value stays
- Acceptance:
  tests/integration/examples/test_daily_compare_job.py::test_a_published_key_that_both_vendors_delete_blocks_its_day

#### Scenario: A day whose claims change is compared again

- **WHEN** claims arrive between a day's read and its publication, once or at every read
- **THEN** in the first case the new claims decide what is published, and in the second the day is
  reported as an error after three reads
- Acceptance:
  tests/integration/examples/test_daily_compare_job.py::test_a_day_whose_claims_change_is_read_again,
  tests/integration/examples/test_daily_compare_job.py::test_a_day_that_never_settles_is_reported

## MODIFIED Requirements

### Requirement: Lake tables live in policy namespaces

A lake table SHALL be declared in one of the closed set of namespaces: `raw` for ODS landing and
claims, `curated` for exported history and compared values in the facts zone, and `research` for
research-derived data. A
declaration MUST name its namespace from that set, and its table is created in that namespace's
schema. A namespace is not an authorization or retention boundary; the catalog is.

#### Scenario: A declared namespace outside the set is refused

- **WHEN** a lake table declaration names a namespace other than `raw`, `curated` or `research`
- **THEN** the declaration fails naming the namespace
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_dataset.py::test_a_namespace_outside_the_set_is_refused

#### Scenario: An exported table is created in the curated namespace

- **WHEN** an exported table is written for the first time
- **THEN** its namespace schema is created when absent, and the table is created in that schema
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_an_exported_table_is_created_in_the_curated_namespace

#### Scenario: A raw table is created in the raw namespace

- **WHEN** a raw ODS table is landed for the first time
- **THEN** its namespace schema is created when absent, and the table is created in that schema
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_a_raw_table_is_created_in_the_raw_namespace

#### Scenario: A research table is created in the research namespace

- **WHEN** a research-derived table is written for the first time
- **THEN** its namespace schema is created when absent, and the table is created in that schema
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_research.py::test_a_research_table_is_created_in_the_research_namespace

### Requirement: Each table has one writer

Exported history SHALL be written only by the exporter and compared values only with their
verdicts, both into `curated`; raw ODS only by the raw landing and claims only by the claim append,
both into `raw`; research-derived data only by partition replacement into `research`. The exporter,
the raw landing, the claim append and the partition replacement MUST refuse another namespace before
they read or write the catalog.

#### Scenario: The exporter refuses a table outside curated

- **WHEN** the exporter is given a declaration in another namespace
- **THEN** it fails naming the namespace, and the catalog is untouched
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_an_export_outside_the_curated_namespace_is_refused

#### Scenario: The raw landing refuses a table outside raw

- **WHEN** the raw landing is given a declaration in another namespace
- **THEN** it fails naming the namespace, and the catalog is untouched
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_a_raw_landing_outside_the_raw_namespace_is_refused

#### Scenario: Research replacement refuses a table outside research

- **WHEN** research partition replacement is given a declaration in another namespace
- **THEN** it fails naming the namespace, and the catalog is untouched
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_research.py::test_a_research_replacement_outside_the_research_namespace_is_refused

#### Scenario: A claims table outside raw is refused

- **WHEN** a claims table in another namespace is created, appended to or read
- **THEN** the call fails naming the namespace, and the catalog is untouched
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_claims.py::test_a_claims_table_outside_the_raw_namespace_is_refused

### Requirement: The lake write discipline is set before every write

Before a lake writer commits, the catalog SHALL have row inlining off and expiry set to a long
global interval, because DuckLake has no per-table expiry. Every export or raw landing revision
MUST be recorded as an appended row of its table's manifest, so a snapshot's id is the cursor and
the backtrace pin.

#### Scenario: A writer sets inlining off and a long expiry

- **WHEN** the exporter, the raw landing or the research replacement writes a day
- **THEN** the catalog's inlining row limit is zero and its expiry is the long global interval
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_the_export_sets_the_catalog_options_and_partitions_the_table_once,
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_the_landing_sets_the_write_discipline,
  tests/unit/di_effect_data/io/storage/lakehouse/test_research.py::test_the_research_writer_sets_the_write_discipline

#### Scenario: Creating a claims table or the verdict log sets the discipline

- **WHEN** a dataset's claims table or the verdict log is created
- **THEN** the catalog's inlining row limit is zero and its expiry is the long global interval
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_claims.py::test_creating_a_claims_table_sets_the_write_discipline,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_creating_the_log_sets_the_write_discipline

#### Scenario: A revision appends a manifest row

- **WHEN** an export or a raw landing adds a revision
- **THEN** the manifest holds the earlier revision rows unchanged and one appended row for the new
  revision
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_rows_added_to_a_closed_partition_are_appended_as_a_revision,
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_a_new_fingerprint_appends_the_next_revision
