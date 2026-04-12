"""Tests for chronicle row normalization helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.chronicle_rows import chronicle_compaction_required
from di_effect_contracts.repo.chronicle_rows import chronicle_entry_kind
from di_effect_contracts.repo.chronicle_rows import chronicle_is_event
from di_effect_contracts.repo.chronicle_rows import chronicle_row_timestamp
from di_effect_contracts.repo.chronicle_rows import chronicle_row_tokens
from di_effect_contracts.repo.chronicle_rows import chronicle_row_type
from di_effect_contracts.repo.chronicle_rows import chronicle_string_tokens
from di_effect_contracts.repo.chronicle_rows import chronicle_task_kernel_metadata_snapshot
from di_effect_contracts.repo.chronicle_rows import chronicle_transition_reuse_decisions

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

    assert chronicle_row_type(row) == 'kernel.chronicle'
    assert chronicle_is_event(row) is True
    assert chronicle_entry_kind(row) == 'plan'
    assert chronicle_row_timestamp(row) == '2026-04-10T00:00:00Z'
    assert chronicle_row_tokens(row, key='subject_ids') == ['repo.kernel']
    assert chronicle_string_tokens(['a', '', 'b']) == ['a', 'b']
    assert chronicle_string_tokens('reuse') == ['reuse']


def test_chronicle_row_tokens_apply_compatibility_fallbacks() -> None:
    row = {
        'stage': 'commit',
        'pivot_ids': ['repo.kernel'],
        'reuse_decision': 'extract',
        'compaction_required': True,
    }

    assert chronicle_row_tokens(row, key='subject_ids') == ['repo.kernel']
    assert chronicle_row_tokens(row, key='transition_ids') == ['transition.commit.repo.kernel']
    assert chronicle_transition_reuse_decisions(row) == ['extract']
    assert chronicle_compaction_required(row) is True


def test_chronicle_task_kernel_metadata_snapshot_promotes_frontload_to_required() -> None:
    payload = chronicle_task_kernel_metadata_snapshot(
        {
            'stage': 'commit',
            'pivot_ids': ['repo.kernel'],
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
