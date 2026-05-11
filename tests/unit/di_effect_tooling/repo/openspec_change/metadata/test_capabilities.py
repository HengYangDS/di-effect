"""Tests for di_effect_tooling.repo.openspec_change.metadata.capabilities."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.openspec_change.metadata.capabilities as module

# ============================================================================
# Tests
# ============================================================================


def test_validate_proposal_capability_metadata_requires_metadata_text() -> None:
    assert module.validate_proposal_capability_metadata(
        section=module.NEW_CAPABILITIES_SECTION,
        capability='quality',
        metadata='   ',
    ) == ('capability `quality` missing required metadata after colon',)


def test_validate_proposal_capability_metadata_requires_new_capability_invariant_and_reason() -> (
    None
):
    assert module.validate_proposal_capability_metadata(
        section=module.NEW_CAPABILITIES_SECTION,
        capability='repo-ontology-governance',
        metadata='primary invariant=canonical ontology',
    ) == (
        'new capability `repo-ontology-governance` missing `reason=` metadata',
        'capability `repo-ontology-governance` missing `subject=` metadata',
        'capability `repo-ontology-governance` missing `reuse=` metadata',
    )


def test_validate_proposal_capability_metadata_requires_modified_capability_change() -> None:
    assert module.validate_proposal_capability_metadata(
        section=module.MODIFIED_CAPABILITIES_SECTION,
        capability='quality',
        metadata='primary invariant=repo proof behavior',
    ) == (
        'capability `quality` missing `subject=` metadata',
        'capability `quality` missing `reuse=` metadata',
        'modified capability `quality` missing `change=` metadata',
    )


def test_validate_proposal_capability_metadata_rejects_retired_via_for_active_changes() -> None:
    assert module.validate_proposal_capability_metadata(
        section=module.MODIFIED_CAPABILITIES_SECTION,
        capability='quality',
        metadata='subject=proof-runtime; reuse=extend; via=proof-baseline; change=demo',
    ) == (
        'modified capability `quality` uses retired `via=` metadata; route active changes directly by live capability name',
    )


def test_validate_proposal_capability_metadata_rejects_invalid_reuse_value() -> None:
    assert module.validate_proposal_capability_metadata(
        section=module.MODIFIED_CAPABILITIES_SECTION,
        capability='quality',
        metadata='subject=proof-runtime; reuse=fork; change=demo',
    ) == (
        'capability `quality` has invalid `reuse=` metadata `fork`; expected one of reuse, extend, extract, new',
    )


def test_validate_proposal_capability_metadata_rejects_new_capability_declaring_pure_reuse() -> (
    None
):
    assert module.validate_proposal_capability_metadata(
        section=module.NEW_CAPABILITIES_SECTION,
        capability='output-governance',
        metadata='subject=report-surfaces; reuse=reuse; primary invariant=report owner; reason=demo',
    ) == (
        'new capability `output-governance` uses contradictory `reuse=reuse`; route it through Modified Capabilities or declare an extracting/new owner',
    )


def test_validate_proposal_capability_metadata_rejects_modified_capability_declaring_new_owner() -> (
    None
):
    assert module.validate_proposal_capability_metadata(
        section=module.MODIFIED_CAPABILITIES_SECTION,
        capability='quality',
        metadata='subject=proof-runtime; reuse=new; change=demo requirement update',
    ) == (
        'modified capability `quality` uses contradictory `reuse=new`; new owner creation belongs in New Capabilities',
    )


def test_validate_proposal_capability_metadata_accepts_current_live_contract() -> None:
    assert (
        module.validate_proposal_capability_metadata(
            section=module.MODIFIED_CAPABILITIES_SECTION,
            capability='quality',
            metadata='subject=proof-runtime; reuse=extend; change=demo requirement update',
        )
        == ()
    )
