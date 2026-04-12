"""Tests for ``di_effect_tooling.work_tracking.task_refresh``."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.work_tracking.task_refresh import open_task_refresh_fields

# ============================================================================
# Tests
# ============================================================================


def test_open_task_refresh_fields_detects_kernel_compaction_metadata_drift():
    current = {
        'title': 'Refactor: packages/kernel.py',
        'goal': 'Extract reusable shared kernel for packages/kernel.py.',
        'scope': 'refactor-evolution',
        'priority': 3,
        'acceptance': ['One canonical shared kernel remains.'],
        'risk_budget': 'medium',
        'responsible_agent_id': 'agent-1',
        'commit_type': 'refactor',
        'files': ['packages/kernel.py'],
        'recommended_lane': '',
        'kernel_compaction_frontload': False,
        'compaction_required': False,
        'transition_reuse_decisions': [],
        'subject_ids': [],
        'transition_ids': [],
    }
    task_spec = {
        **current,
        'recommended_lane': 'kernel',
        'kernel_compaction_frontload': True,
        'compaction_required': True,
        'transition_reuse_decisions': ['extract'],
        'subject_ids': ['repo.kernel'],
        'transition_ids': ['transition.commit.repo.kernel'],
    }

    changed = open_task_refresh_fields(current=current, task_spec=task_spec)

    assert changed == [
        'recommended_lane',
        'kernel_compaction_frontload',
        'compaction_required',
        'transition_reuse_decisions',
        'subject_ids',
        'transition_ids',
    ]
