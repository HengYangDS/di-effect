## MODIFIED Requirements

### Requirement: REQ-PIT-001

The platform MUST support point-in-time recovery from an immutable claims table and an as-of-k
derived view. Each claim MUST record its valid time and its knowledge time separately; a read at a
knowledge cutoff MUST return the state known at that cutoff; a late event MUST append a claim
without rewriting a published row or inverting an interval; and merging a stream at once MUST
equal applying it in batches.

#### Scenario: recover-point-in-time

- **WHEN** a series of CDC events are recorded in the chronicle.
- **THEN** the platform MUST be able to recover the state of any dataset at a specific PIT.
- **AND** the recovered state MUST match the expected state at that timestamp.
- Acceptance:
  tests/unit/di_effect_data/cdc/state/test_zipper.py::test_the_state_at_a_timestamp_is_recovered_from_the_zipper

#### Scenario: an earlier knowledge cutoff reads the old state

- GIVEN claims recorded with knowledge times
- WHEN the view is read at an earlier knowledge cutoff
- THEN the read MUST return the state known at that cutoff
- AND a claim whose knowledge time is later than the cutoff MUST NOT appear in the read
- Acceptance:
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_a_read_at_an_earlier_knowledge_cutoff_returns_the_old_state,
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_an_earlier_cutoff_excludes_a_later_known_claim

#### Scenario: a late event appends a claim and never inverts an interval

- GIVEN a published zipper state
- WHEN a late event whose valid time precedes the current start is applied
- THEN it MUST append an immutable claim and MUST NOT rewrite a published row
- AND the view at a later knowledge cutoff MUST show the late claim only in its own valid interval
- AND every interval of the view MUST stay half-open and ascending
- Acceptance:
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_a_late_event_appends_a_claim_and_never_inverts_an_interval,
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_a_late_event_changes_only_the_read_at_a_later_cutoff

#### Scenario: merge and apply share one derivation

- GIVEN a stream of CDC events
- WHEN it is merged at once or applied to the view in batches
- THEN both paths MUST return the same zipper rows
- Acceptance:
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_merge_equals_apply,
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_merge_equals_apply_with_a_late_event

### Requirement: Generic Multi-Source Fusion

Multi-source CDC fusion MUST support an arbitrary number of input sources. It MUST stamp each
fused event with the caller's arrival time, MUST refuse a batch without one, and MUST resolve an
equal timestamp by the declared source priority, the first source first, never by arrival order.

#### Scenario: Generic Source Fusion Verification

- GIVEN three distinct row sets (RDBMS, CSV, API)
- WHEN `build_fused_cdc_payload` is called
- THEN the resulting payload MUST include events from all three sources correctly merged by
  timestamp
- Acceptance:
  tests/unit/di_effect_data/cdc/test_multi_source.py::test_fused_cdc_orders_three_sources_without_mutating_rows

#### Scenario: an equal timestamp follows the declared source priority

- GIVEN two sources report the same key at the same timestamp with different values
- WHEN the fusion merges them, whichever order the rows arrive
- THEN the first declared source MUST win
- AND the latest-source count MUST follow the same winner
- Acceptance:
  tests/unit/di_effect_data/cdc/test_multi_source.py::test_merge_latest_rows_keeps_the_first_source_on_equal_timestamp,
  tests/unit/di_effect_data/cdc/test_multi_source.py::test_fused_cdc_equal_timestamps_follow_declared_source_priority

#### Scenario: fused rows without an arrival time are refused

- GIVEN source rows and no arrival time for the fused batch
- WHEN the fusion builds the CDC payload
- THEN it MUST be refused rather than given a time derived from the source timestamp
- Acceptance:
  tests/unit/di_effect_data/cdc/test_multi_source.py::test_fused_cdc_refuses_rows_without_ingest_time,
  tests/unit/di_effect_data/cdc/test_multi_source.py::test_multi_source_cdc_refuses_a_missing_ingest_time

## ADDED Requirements

### Requirement: CDC Time Layers

The data platform MUST keep valid time, row knowledge time and table snapshot time apart on every
CDC claim. An event MUST carry its arrival time; an optional provider time MUST carry a declared
basis and MUST NOT be filled with an invented value; the snapshot time MUST stay a read pin and
MUST NOT be a claim field.

#### Scenario: an event without an arrival time is refused

- GIVEN a CDC event that carries no arrival time
- WHEN it is normalized or merged
- THEN it MUST be refused rather than given the source time
- Acceptance:
  tests/unit/di_effect_data/cdc/events/test_normalize.py::test_an_event_without_an_arrival_time_is_refused,
  tests/unit/di_effect_data/cdc/events/test_normalize.py::test_normalize_cdc_event_errors

#### Scenario: a claim keeps valid time, arrival time and knowledge time apart

- GIVEN CDC events whose arrival time differs from their source time
- WHEN their claims and zipper rows are built
- THEN each claim MUST carry its valid time, its arrival time and its knowledge time as separate
  fields
- AND a claim without its own knowledge time MUST take the arrival time
- AND a zipper row MUST carry the valid interval from valid time and the knowledge time separately
- Acceptance:
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_a_claim_carries_valid_time_arrival_time_and_knowledge_time_apart,
  tests/unit/di_effect_data/cdc/events/test_normalize.py::test_known_from_defaults_to_the_arrival_time,
  tests/unit/di_effect_data/cdc/state/test_zipper.py::test_zipper_rows_carry_valid_time_and_knowledge_time_separately

#### Scenario: a provider time needs a declared basis

- GIVEN an event that states a provider time
- WHEN it has no basis or a basis outside the declared set
- THEN it MUST be refused
- AND an event without a provider time MUST keep none
- Acceptance:
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_a_provider_time_needs_a_declared_basis,
  tests/unit/di_effect_data/cdc/state/test_claims.py::test_a_provider_time_with_a_basis_is_recorded

### Requirement: Late Policy Governs Late Events

The platform MUST read `backfill.late_policy` from pipeline metadata and apply it to CDC events
behind the watermark: `drop` discards them, `reprocess` accepts them as claims and `quarantine`
sets them aside. An absent policy MUST reprocess, a value outside the three MUST be refused, and
an event at or after the watermark MUST always be accepted.

#### Scenario: a declared policy routes an event behind the watermark

- GIVEN pipeline metadata declaring drop, reprocess or quarantine
- WHEN a batch holds an event whose source time is before the watermark
- THEN the event MUST be routed to the list the policy names
- AND the event MUST be accepted as a claim only under reprocess
- Acceptance:
  tests/unit/di_effect_data/cdc/test_late_policy.py::test_apply_late_policy_drops_events_before_the_watermark,
  tests/unit/di_effect_data/cdc/test_late_policy.py::test_apply_late_policy_reprocesses_events_before_the_watermark,
  tests/unit/di_effect_data/cdc/test_late_policy.py::test_apply_late_policy_quarantines_events_before_the_watermark

#### Scenario: the policy is read from metadata and defaults to reprocess

- GIVEN pipeline metadata with or without `backfill.late_policy`
- WHEN the policy is read
- THEN a declared drop, reprocess or quarantine MUST be returned
- AND an absent key MUST return reprocess
- AND any other value MUST be refused
- Acceptance:
  tests/unit/di_effect_data/cdc/test_late_policy.py::test_read_late_policy_returns_the_declared_policy,
  tests/unit/di_effect_data/cdc/test_late_policy.py::test_read_late_policy_defaults_to_reprocess,
  tests/unit/di_effect_data/cdc/test_late_policy.py::test_read_late_policy_refuses_an_unknown_policy

#### Scenario: an event at or after the watermark is always accepted

- GIVEN a batch with an event whose source time equals or follows the watermark
- WHEN the late policy is applied
- THEN the event MUST be accepted under every policy
- Acceptance:
  tests/unit/di_effect_data/cdc/test_late_policy.py::test_apply_late_policy_accepts_events_at_or_after_the_watermark
