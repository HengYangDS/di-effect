"""Tests for di_effect_tooling.repo.task_execution.transition_context."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_execution.transition_context as module
from di_effect_tooling.repo.chronicle.resolution import CHRONICLE_JSONL_REL
from di_effect_tooling.repo.control_plane.paths import resolve_control_plane_state_root

# ============================================================================
# Tests
# ============================================================================


def test_resolve_task_execution_transition_rows_prefers_execution_record() -> None:
    result = module.resolve_task_execution_transition_rows(
        'task-1',
        execution={
            'transitions': [
                {
                    'stage': 'commit',
                    'reuse_decision': 'extract',
                    'subject_ids': ['repo.execution'],
                    'compaction_required': True,
                }
            ]
        },
        control_plane_tasks={
            'task-1': {
                'transitions': [
                    {
                        'stage': 'commit',
                        'reuse_decision': 'extend',
                        'subject_ids': ['repo.control'],
                    }
                ]
            }
        },
    )

    assert result == [
        {
            'id': 'transition.commit.repo.execution',
            'stage': 'commit',
            'reuse_decision': 'extract',
            'subject_ids': ['repo.execution'],
            'compaction_required': True,
        }
    ]


def test_resolve_task_execution_transition_rows_falls_back_to_control_plane_tasks() -> None:
    result = module.resolve_task_execution_transition_rows(
        'task-1',
        execution={'transitions': []},
        control_plane_tasks={
            'task-1': {
                'transitions': [
                    {
                        'stage': 'commit',
                        'reuse_decision': 'extend',
                        'subject_ids': ['repo.control'],
                    }
                ]
            }
        },
    )

    assert result == [
        {
            'id': 'transition.commit.repo.control',
            'stage': 'commit',
            'reuse_decision': 'extend',
            'subject_ids': ['repo.control'],
        }
    ]


def test_load_control_plane_task_rows_reads_explicit_root(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    primary.mkdir()
    captured = {}

    def _fake_load(path: Path) -> object:
        captured['chronicle_file'] = path
        return [{'payload': {'type': 'task.add', 'task_id': 'task-1'}}]

    def _fake_normalize(_row: object) -> object:
        return {
            'type': 'task.add',
            'task_id': 'task-1',
            'transitions': [
                {
                    'stage': 'commit',
                    'reuse_decision': 'extract',
                    'subject_ids': ['repo.kernel'],
                    'compaction_required': True,
                }
            ],
        }

    def _fake_build_state(events: object) -> object:
        captured['events'] = list(events)
        return ({'task-1': {'task_id': 'task-1', 'transitions': events[0]['transitions']}}, [])

    monkeypatch.setattr(module, 'load_transition_chronicle_rows', _fake_load)
    monkeypatch.setattr(module, 'normalize_transition_chronicle_event', _fake_normalize)
    monkeypatch.setattr(module, '_control_plane_build_state_callable', lambda: _fake_build_state)

    rows = module.load_control_plane_task_rows(primary)

    assert (
        captured['chronicle_file']
        == resolve_control_plane_state_root(primary) / CHRONICLE_JSONL_REL
    )
    assert captured['events'][0]['task_id'] == 'task-1'
    assert rows == {
        'task-1': {
            'task_id': 'task-1',
            'transitions': [
                {
                    'stage': 'commit',
                    'reuse_decision': 'extract',
                    'subject_ids': ['repo.kernel'],
                    'compaction_required': True,
                }
            ],
        }
    }
