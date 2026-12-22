## ADDED Requirements

### Requirement: Dataset Contract

The platform MUST validate one versioned `DatasetContract` merging identity, fact shape, sources,
read modes, arbitration, comparison, coverage, completeness, revision, window, gate, quality,
retention and evidence. The mode MUST follow from `fact_kind` and `temporal_shape`; an event fact
without a row-level `as_of` read, a missing section, an unknown value or a gate that is not
fail-closed MUST be refused.

#### Scenario: a contract with every required section validates

- GIVEN a contract declaring every required section with valid values
- WHEN the contract is validated
- THEN the report MUST have no issue
- Acceptance:
  tests/unit/di_effect_data/contract/test_dataset.py::test_a_complete_contract_validates

#### Scenario: a missing section or an unknown value is refused

- GIVEN a contract missing a required section, naming an unknown source kind or read mode, or
  declaring a gate that is not fail-closed
- WHEN the contract is validated
- THEN the report MUST name the refused section or value
- Acceptance:
  tests/unit/di_effect_data/contract/test_dataset.py::test_contract_refuses_a_missing_section,
  tests/unit/di_effect_data/contract/test_dataset.py::test_contract_refuses_an_unknown_source_kind_and_read_mode,
  tests/unit/di_effect_data/contract/test_dataset.py::test_contract_refuses_a_gate_that_is_not_fail_closed

#### Scenario: an event contract needs a row-level as_of read

- GIVEN a contract whose `fact_kind` is event
- WHEN the contract declares no `as_of` read mode marked row-level
- THEN the contract MUST be refused
- AND the same contract with a row-level `as_of` read MUST validate
- Acceptance:
  tests/unit/di_effect_data/contract/test_dataset.py::test_event_contract_without_row_level_as_of_is_refused,
  tests/unit/di_effect_data/contract/test_dataset.py::test_event_contract_with_row_level_as_of_validates

#### Scenario: the fact mode follows fact_kind and temporal_shape

- GIVEN a contract's `fact_kind` and `temporal_shape`
- WHEN the mode is derived
- THEN event MUST be append, state with point MUST be revision or document for an object
  reference, and attribute with interval MUST be interval
- AND a state with interval or an attribute with point MUST be refused
- Acceptance:
  tests/unit/di_effect_data/contract/test_dataset.py::test_contract_mode_follows_fact_kind_and_temporal_shape,
  tests/unit/di_effect_data/contract/test_dataset.py::test_contract_mode_refuses_an_unsupported_pair

### Requirement: Domain Reference Objects

The platform MUST model instrument, alias, issuer, trading calendar and session, data source and
licence. An alias MUST carry a supplier validity interval and a knowledge time and resolve at the
read's validity and knowledge time. Licence combination MUST union prohibitions, intersect allowed
purposes and regions, take the smallest retention and the least upper bound classification, and
refuse an empty intersection or a co-location conflict.

#### Scenario: an alias resolves at its validity time and its knowledge time

- GIVEN aliases with a supplier validity interval and a knowledge time
- WHEN an alias is resolved at a valid time and a knowledge time
- THEN it MUST return the instrument of the alias known at that knowledge time and valid at that
  valid time
- AND an alias learned after the cutoff MUST NOT be seen at the earlier cutoff
- Acceptance:
  tests/unit/di_effect_data/domain/test_instrument.py::test_resolve_alias_returns_the_instrument_valid_at_the_time,
  tests/unit/di_effect_data/domain/test_instrument.py::test_a_later_known_alias_changes_only_the_later_read,
  tests/unit/di_effect_data/domain/test_instrument.py::test_records_refuse_empty_identity_text

#### Scenario: licence combination follows the per-key algebra

- GIVEN two sources with licences
- WHEN the licences are combined
- THEN forbidden terms MUST be the union, allowed purposes and regions MUST be the intersection,
  retention MUST be the smallest bound and classification MUST be the least upper bound
- Acceptance:
  tests/unit/di_effect_data/domain/test_source.py::test_combine_licences_unions_prohibitions_and_intersects_purposes,
  tests/unit/di_effect_data/domain/test_source.py::test_combine_licences_takes_the_minimum_retention_and_the_join_classification

#### Scenario: an empty intersection or a co-location conflict is refused

- GIVEN licences with no shared allowed purpose, no shared region, or a co-location ban naming
  another source in the combination
- WHEN the licences are combined
- THEN the combination MUST be refused
- Acceptance:
  tests/unit/di_effect_data/domain/test_source.py::test_combine_licences_refuses_an_empty_purpose_intersection,
  tests/unit/di_effect_data/domain/test_source.py::test_combine_licences_refuses_an_empty_region_intersection,
  tests/unit/di_effect_data/domain/test_source.py::test_combine_licences_refuses_a_colocation_conflict

#### Scenario: the trading calendar answers its days and sessions

- GIVEN a trading calendar with its timezone, trading days and sessions
- WHEN a day is asked for its trading state and sessions
- THEN a declared trading day MUST answer true with its sessions and another day MUST answer false
- AND an unknown timezone or a session closing before it opens MUST be refused
- Acceptance:
  tests/unit/di_effect_data/domain/test_calendar.py::test_calendar_answers_trading_days_and_sessions,
  tests/unit/di_effect_data/domain/test_calendar.py::test_calendar_refuses_an_unknown_timezone_or_bad_session

### Requirement: Claims And Corrections

The platform MUST keep vendor, derived and correction rows in one claims table. A correction MUST
target one claim or key, carry a submitter, a distinct approver, reason, evidence reference, before
and after digests, an idempotent key and a binding, and take its knowledge time at publication,
which a submitter MUST NOT set or backdate. Its content type MUST follow its rule; two corrections
resolving to one row MUST conflict; a version-bound correction MUST expire with an evidence row.

#### Scenario: a correction is a claim of its source with a publication time

- GIVEN a correction record
- WHEN the correction is built
- THEN it MUST keep the source identity and carry submitter, approver, reason, evidence
  reference, before and after digests and the idempotent key
- AND a record carrying `known_from`, a publication time before ingestion or an approver equal to
  the submitter MUST be refused
- Acceptance:
  tests/unit/di_effect_data/contract/test_claims.py::test_a_correction_keeps_the_source_identity_and_carries_provenance,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_correction_cannot_set_known_from_or_backdate_it,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_correction_refuses_a_self_approval

#### Scenario: each correction content type follows its rule

- GIVEN a source's claims and a correction of each content type
- WHEN the corrected source view is derived at a knowledge cutoff
- THEN append MUST add a missing version, be a no-op for an identical version and be refused for
  a different one
- AND overwrite MUST replace an existing target and may write null
- AND delete MUST mask a matching target without rewriting it and be a no-op on a missing target
- AND ignore MUST have no effect
- Acceptance:
  tests/unit/di_effect_data/contract/test_claims.py::test_append_adds_a_missing_version_and_is_idempotent,
  tests/unit/di_effect_data/contract/test_claims.py::test_append_refuses_a_different_version,
  tests/unit/di_effect_data/contract/test_claims.py::test_overwrite_replaces_the_target_and_may_write_null,
  tests/unit/di_effect_data/contract/test_claims.py::test_overwrite_refuses_a_missing_target,
  tests/unit/di_effect_data/contract/test_claims.py::test_delete_masks_the_target_without_rewriting_it,
  tests/unit/di_effect_data/contract/test_claims.py::test_delete_on_a_missing_target_is_a_noop,
  tests/unit/di_effect_data/contract/test_claims.py::test_ignore_has_no_effect

#### Scenario: two corrections resolving to one row are an unresolved conflict

- GIVEN two effective corrections that resolve to one row at a knowledge cutoff
- WHEN the corrected source view is derived
- THEN the view MUST report the row as an unresolved conflict and MUST NOT apply either
- Acceptance:
  tests/unit/di_effect_data/contract/test_claims.py::test_two_effective_corrections_on_one_target_conflict,
  tests/unit/di_effect_data/contract/test_claims.py::test_identical_content_corrections_on_one_target_conflict,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_claim_bound_and_a_key_bound_correction_on_one_row_conflict

#### Scenario: a version-bound correction expires with an evidence row

- GIVEN a version-bound correction and a newer version of its target's key published later
- WHEN the corrected source view is derived at a cutoff after the newer version
- THEN the correction MUST NOT apply and an expiry evidence row MUST name the target, the
  correction and the newer version
- AND a key-bound correction MUST reach only the version at its own publication cut
- Acceptance:
  tests/unit/di_effect_data/contract/test_claims.py::test_a_version_bound_correction_expires_with_a_newer_version,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_key_bound_correction_does_not_reach_a_newer_version

### Requirement: Verdicts And Evidence

The platform MUST record a verdict row for every published value, naming the winning source, rule
version, input digest, evidence reference, knowledge time and the verdict it supersedes. A
correction MUST keep the source identity as provenance, and an earlier knowledge cutoff MUST read
the earlier value and the earlier verdict.

#### Scenario: an earlier cutoff reads the old value and the old verdict

- GIVEN a correction published at a later knowledge time and a verdict that supersedes an earlier
  verdict
- WHEN the corrected view and the verdicts are read at the earlier cutoff
- THEN the old value MUST be returned without the later correction
- AND the earlier verdict MUST be returned and MUST name the verdict it supersedes
- AND a revocation MUST cancel its correction only from the revocation's knowledge time
- Acceptance:
  tests/unit/di_effect_data/contract/test_claims.py::test_an_earlier_cutoff_reads_the_old_value,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_verdict_supersedes_the_earlier_verdict_and_old_k_still_reads_it,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_revocation_cancels_a_correction_from_its_knowledge_time

### Requirement: Two-Source Compare And Gate

The platform MUST compare two sources' corrected views at one knowledge cutoff by the contract's
field comparators and write difference rows with digests and magnitudes only. A difference, an
unresolved correction conflict, a missing source or an issue MUST block the gate; a pending
correction MUST hold it at unknown; a correction rerun at a later cutoff MUST pass when the views
agree; and an earlier cutoff MUST read the old difference and gate.

#### Scenario: two sources are compared at one knowledge cutoff

- GIVEN two sources' corrected views at one knowledge cutoff and a contract's field comparators
- WHEN the sources are compared
- THEN an equal key MUST produce no difference and a differing key MUST produce one difference row
  per differing field with the digest and the magnitude only
- AND a missing key MUST produce a missing difference row
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare.py::test_two_sources_are_compared_at_one_knowledge_cutoff,
  tests/unit/di_effect_data/contract/test_compare.py::test_difference_rows_keep_digests_and_magnitudes_only,
  tests/unit/di_effect_data/contract/test_compare.py::test_decimal_threshold_and_null_semantics

#### Scenario: a conflict blocks the gate

- GIVEN a difference above the field threshold, an unresolved correction conflict or a source
  with no rows at the cutoff
- WHEN the compare runs
- THEN the gate MUST be block or unknown and MUST NOT be pass
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare.py::test_a_difference_blocks_the_gate,
  tests/unit/di_effect_data/contract/test_compare.py::test_an_unresolved_correction_conflict_blocks_the_gate,
  tests/unit/di_effect_data/contract/test_compare.py::test_a_missing_source_blocks_the_gate

#### Scenario: a pending correction holds the gate at unknown

- GIVEN a pending correction naming a key in the partition and no difference
- WHEN the compare runs
- THEN the gate MUST be unknown
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare.py::test_a_pending_correction_holds_the_gate_at_unknown

#### Scenario: a correction rerun passes

- GIVEN a blocked compare and a correction published at a later cutoff that makes the corrected
  views agree
- WHEN the compare is rerun at the later cutoff
- THEN the gate MUST be pass and a verdict row MUST name the winning source, the rule version,
  the input digest, the evidence reference and the verdict it supersedes
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare.py::test_a_correction_rerun_passes,
  tests/unit/di_effect_data/contract/test_compare.py::test_the_daily_two_source_example_blocks_corrects_and_reruns

#### Scenario: an earlier cutoff reads the old difference and gate

- GIVEN a compare that blocked at an earlier cutoff and passed after a correction
- WHEN the compare is read at the earlier cutoff again
- THEN the old difference and the block MUST be returned
- Acceptance:
  tests/unit/di_effect_data/contract/test_compare.py::test_an_earlier_cutoff_reads_the_old_difference_and_gate
