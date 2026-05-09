"""Tests for chronicle row normalization helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.chronicle.rows import chronicle_entry_kind
from di_effect_contracts.repo.chronicle.rows import chronicle_is_event
from di_effect_contracts.repo.chronicle.rows import chronicle_row_timestamp
from di_effect_contracts.repo.chronicle.rows import chronicle_row_tokens
from di_effect_contracts.repo.chronicle.rows import chronicle_string_tokens
from di_effect_contracts.repo.chronicle.transition_projection import chronicle_compaction_required
from di_effect_contracts.repo.chronicle.transition_projection import (
    chronicle_task_kernel_metadata_snapshot,
)
from di_effect_contracts.repo.chronicle.transition_projection import (
    chronicle_transition_contract_rows,
)
from di_effect_contracts.repo.chronicle.transition_projection import (
    chronicle_transition_reuse_decisions,
)

# ============================================================================
# Tests
# ============================================================================


def test_chronicle_row_helpers_normalize_fields() -> None:
    row = {
        'type': 'kernel.chronicle',
        'entry_kind': 'plan',
        'recorded_at_utc': '2026-04-10T00:00:00Z',
        'subject_ids': ['repo.kernel', ''],
    }

    assert chronicle_is_event(row) is True
    assert chronicle_entry_kind(row) == 'plan'
    assert chronicle_row_timestamp(row) == '2026-04-10T00:00:00Z'
    assert chronicle_row_tokens(row, key='subject_ids') == ['repo.kernel']
    assert chronicle_string_tokens(['a', '', 'b']) == ['a', 'b']
    assert chronicle_string_tokens('reuse') == ['reuse']


def test_chronicle_row_tokens_normalize_subject_backed_metadata() -> None:
    row = {
        'stage': 'commit',
        'subject_ids': ['repo.kernel'],
        'reuse_decision': 'extract',
        'compaction_required': True,
    }

    assert chronicle_row_tokens(row, key='subject_ids') == ['repo.kernel']
    assert chronicle_row_tokens(row, key='transition_ids') == ['transition.commit.repo.kernel']
    assert chronicle_transition_reuse_decisions(row) == ['extract']
    assert chronicle_compaction_required(row) is True


def test_chronicle_row_tokens_derive_lowercased_transition_ids_from_stage_and_subjects() -> None:
    row = {
        'stage': 'COMMIT',
        'subject_ids': ['repo.kernel', 'repo.kernel'],
    }

    assert chronicle_row_tokens(row, key='transition_ids') == ['transition.commit.repo.kernel']


def test_chronicle_transition_contract_rows_drive_metadata_and_contract_tokens() -> None:
    row = {
        'transitions': [
            {
                'stage': 'commit',
                'subject_ids': ['repo.kernel'],
                'contract_ids': ['kernel-governance'],
                'proof_set_ids': ['kernel-fast'],
                'reuse_decision': 'extract',
                'inscription_refs': ['system/routing.toml'],
            }
        ]
    }

    assert chronicle_transition_contract_rows(row) == [
        {
            'id': 'transition.commit.repo.kernel',
            'stage': 'commit',
            'subject_ids': ['repo.kernel'],
            'contract_ids': ['kernel-governance'],
            'proof_set_ids': ['kernel-fast'],
            'reuse_decision': 'extract',
            'compaction_required': True,
            'inscription_refs': ['system/routing.toml'],
        }
    ]
    assert chronicle_row_tokens(row, key='transition_ids') == ['transition.commit.repo.kernel']
    assert chronicle_row_tokens(row, key='subject_ids') == ['repo.kernel']
    assert chronicle_row_tokens(row, key='contract_ids') == ['kernel-governance']
    assert chronicle_row_tokens(row, key='proof_set_ids') == ['kernel-fast']
    assert chronicle_transition_reuse_decisions(row) == ['extract']
    assert chronicle_compaction_required(row) is True
    assert chronicle_task_kernel_metadata_snapshot(row)['subject_ids'] == ['repo.kernel']


def test_chronicle_task_kernel_metadata_snapshot_promotes_frontload_to_required() -> None:
    payload = chronicle_task_kernel_metadata_snapshot(
        {
            'stage': 'commit',
            'subject_ids': ['repo.kernel'],
            'kernel_compaction_frontload': True,
        }
    )

    assert payload == {
        'recommended_lane': '',
        'kernel_compaction_frontload': True,
        'compaction_required': True,
        'transition_reuse_decisions': [],
        'subject_ids': ['repo.kernel'],
        'transition_ids': ['transition.commit.repo.kernel'],
    }
