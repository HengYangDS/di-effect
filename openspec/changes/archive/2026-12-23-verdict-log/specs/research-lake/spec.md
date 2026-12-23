## ADDED Requirements

### Requirement: Published Verdicts Form One Append-Only Log

Verdicts and the evidence row they name SHALL be published in one commit that rests on every table
the compare read. For each key a new verdict SHALL be later than its last published one and SHALL
supersede exactly it; otherwise the publication MUST fail and leave no row. The same verdicts
published again MUST write nothing. Only a passing compare under its own cutoff's rules SHALL be
published.

#### Scenario: A published compare is the next one's previous verdict

- **WHEN** a passing compare is published and its keys are read at a later cutoff and at an earlier
  one
- **THEN** the later read returns its verdicts in the form the compare takes, the earlier read
  returns none, and the evidence row that they name is stored
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_verdicts.py::test_a_blocked_day_is_corrected_published_and_read_at_both_cutoffs

#### Scenario: A pinned read repeats

- **WHEN** a verdict is published after a snapshot and the log is read at that snapshot
- **THEN** the read returns what the log held then
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_verdicts.py::test_a_pinned_read_does_not_see_a_verdict_published_later

#### Scenario: A rule change is published only with a release

- **WHEN** a new rule names another winner for a published key
- **THEN** the compare judged against the log blocks, and with a named release its verdict is
  published and supersedes the earlier one
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_verdicts.py::test_a_rule_change_needs_a_release_to_be_published

#### Scenario: Publishing again writes nothing

- **WHEN** the same compare is run and published a second time
- **THEN** no row is appended and the publication reports zero
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_verdicts.py::test_publishing_again_writes_nothing

#### Scenario: Changed claims refuse the publication

- **WHEN** a claim is added to a compared table after the compare's snapshot
- **THEN** the publication fails with the stale check and both tables are unchanged
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_verdicts.py::test_changed_claims_refuse_the_publication

#### Scenario: Two publishers of one key leave one verdict

- **WHEN** another process publishes a verdict for the same key while a publication is open
- **THEN** the open one fails with the stale check, and the other process's verdict is the only one
- **AND** when the other process publishes another dataset instead, both are published
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_verdicts.py::test_a_second_publisher_of_the_key_refuses_the_first,
  tests/integration/di_effect_data/test_ducklake_verdicts.py::test_another_datasets_publication_costs_one_attempt

#### Scenario: A publication that would break the order is refused

- **WHEN** the compare did not pass, replays older rules, has a cutoff in the future, was judged
  without the published verdict, is not later than it, or has a stored verdict's id with other
  content
- **THEN** the publication fails naming the cause and both tables are unchanged
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_compare_that_did_not_pass_is_not_published,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_replay_under_older_rules_is_not_published,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_cutoff_in_the_future_is_refused,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_compare_judged_without_the_log_is_refused,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_verdict_not_later_than_the_last_one_is_refused,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_second_verdict_at_one_cutoff_is_refused,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_stored_id_with_other_content_is_refused
