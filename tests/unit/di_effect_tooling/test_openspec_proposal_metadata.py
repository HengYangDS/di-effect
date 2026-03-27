"""Tests for di_effect_tooling.repo.openspec_proposal_metadata."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.openspec_proposal_metadata as module

# ============================================================================
# Tests
# ============================================================================


def test_validate_proposal_capability_metadata_requires_metadata_text():
    assert module.validate_proposal_capability_metadata(
        section=module.NEW_CAPABILITIES_SECTION,
        capability='quality',
        metadata='   ',
    ) == ('capability `quality` missing required metadata after colon',)


def test_validate_proposal_capability_metadata_requires_new_capability_invariant_and_reason():
    assert module.validate_proposal_capability_metadata(
        section=module.NEW_CAPABILITIES_SECTION,
        capability='repo-ontology-governance',
        metadata='primary invariant=canonical ontology',
    ) == ('new capability `repo-ontology-governance` missing `reason=` metadata',)


def test_validate_proposal_capability_metadata_requires_modified_capability_change():
    assert module.validate_proposal_capability_metadata(
        section=module.MODIFIED_CAPABILITIES_SECTION,
        capability='quality',
        metadata='primary invariant=repo proof behavior',
    ) == ('modified capability `quality` missing `change=` metadata',)


def test_validate_proposal_capability_metadata_rejects_legacy_via_for_active_changes():
    assert module.validate_proposal_capability_metadata(
        section=module.MODIFIED_CAPABILITIES_SECTION,
        capability='quality',
        metadata='primary invariant=repo proof behavior; via=proof-baseline; change=demo',
    ) == (
        'modified capability `quality` uses legacy `via=` metadata; route active changes directly by live capability name',
    )


def test_validate_proposal_capability_metadata_allows_legacy_via_when_opted_in():
    assert (
        module.validate_proposal_capability_metadata(
            section=module.MODIFIED_CAPABILITIES_SECTION,
            capability='quality',
            metadata='primary invariant=repo proof behavior; via=proof-baseline; change=demo',
            allow_legacy_via=True,
        )
        == ()
    )


def test_validate_proposal_capability_metadata_accepts_current_live_contract():
    assert (
        module.validate_proposal_capability_metadata(
            section=module.MODIFIED_CAPABILITIES_SECTION,
            capability='quality',
            metadata='primary invariant=repo proof behavior; change=demo requirement update',
        )
        == ()
    )
