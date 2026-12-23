## MODIFIED Requirements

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
- AND a record carrying `known_from`, a publication time before ingestion, an approver equal to
  the submitter or an after digest that is not its payload's MUST be refused
- Acceptance:
  tests/unit/di_effect_data/contract/test_claims.py::test_a_correction_keeps_the_source_identity_and_carries_provenance,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_correction_cannot_set_known_from_or_backdate_it,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_correction_refuses_a_self_approval,
  tests/unit/di_effect_data/contract/test_claims.py::test_a_declared_digest_that_is_not_the_payloads_is_refused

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
