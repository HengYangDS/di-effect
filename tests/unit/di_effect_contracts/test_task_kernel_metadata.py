"""Tests for ``di_effect_contracts.repo.task_kernel_metadata``."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from di_effect_contracts.repo.task_kernel_metadata import merge_task_kernel_metadata_snapshots
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_bool
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_patch
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_snapshot
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_tokens

# ============================================================================
# Tests
# ============================================================================


def test_normalize_task_kernel_metadata_tokens_deduplicates_and_strips():
    assert normalize_task_kernel_metadata_tokens([' repo.kernel ', '', 'repo.kernel']) == [
        'repo.kernel'
    ]
    assert normalize_task_kernel_metadata_tokens('repo.kernel, repo.graph, repo.kernel') == [
        'repo.kernel',
        'repo.graph',
    ]


def test_normalize_task_kernel_metadata_bool_handles_string_tokens():
    assert normalize_task_kernel_metadata_bool('true') is True
    assert normalize_task_kernel_metadata_bool('0') is False


def test_normalize_task_kernel_metadata_snapshot_provides_defaults():
    payload = normalize_task_kernel_metadata_snapshot({})

    assert payload == {
        'recommended_lane': '',
        'kernel_compaction_frontload': False,
        'compaction_required': False,
        'transition_reuse_decisions': [],
        'subject_ids': [],
        'transition_ids': [],
    }


def test_normalize_task_kernel_metadata_patch_reads_mapping_and_namespace():
    mapping = normalize_task_kernel_metadata_patch(
        {
            'recommended_lane': 'kernel',
            'kernel_compaction_frontload': 'true',
            'transition_reuse_decisions': 'extract, unify',
        }
    )
    namespace = normalize_task_kernel_metadata_patch(
        SimpleNamespace(
            compaction_required=True,
            subject_ids=['repo.kernel'],
            transition_ids=['transition.commit.repo.kernel'],
        )
    )

    assert mapping == {
        'recommended_lane': 'kernel',
        'kernel_compaction_frontload': True,
        'transition_reuse_decisions': ['extract', 'unify'],
    }
    assert namespace == {
        'compaction_required': True,
        'subject_ids': ['repo.kernel'],
        'transition_ids': ['transition.commit.repo.kernel'],
    }


def test_normalize_task_kernel_metadata_patch_reads_payload_backed_mapping():
    payload = normalize_task_kernel_metadata_patch(
        {
            'payload': {
                'recommended_lane': 'kernel',
                'transition_reuse_decisions': ['extract'],
            }
        }
    )

    assert payload == {
        'recommended_lane': 'kernel',
        'transition_reuse_decisions': ['extract'],
    }


def test_merge_task_kernel_metadata_snapshots_merges_explicit_and_derived_sources():
    payload = merge_task_kernel_metadata_snapshots(
        {
            'recommended_lane': 'kernel',
            'subject_ids': ['repo.kernel'],
            'transition_reuse_decisions': [],
        },
        {
            'kernel_compaction_frontload': True,
            'compaction_required': True,
            'transition_reuse_decisions': ['extract', 'extract'],
            'transition_ids': ['transition.commit.repo.kernel'],
        },
    )

    assert payload == {
        'recommended_lane': 'kernel',
        'kernel_compaction_frontload': True,
        'compaction_required': True,
        'transition_reuse_decisions': ['extract'],
        'subject_ids': ['repo.kernel'],
        'transition_ids': ['transition.commit.repo.kernel'],
    }
