"""Tests for compact control-plane board task rendering."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_cli.control_plane.state.views._board_tasks as _board_tasks

# ============================================================================
# Tests
# ============================================================================


def test_render_task_line_bounds_file_preview(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        _board_tasks,
        '_task_core_meta',
        lambda *args, **kwargs: ([], {}, object()),
    )
    files = [f'packages/demo/{index}.py' for index in range(8)]

    line = _board_tasks._render_task_line(  # noqa: SLF001
        {'id': 'task-1', 'title': 'Demo task', 'files': files},
        None,
        None,
        None,
        None,
        root=tmp_path,
        handoffs_dir=None,
    )

    assert 'files: packages/demo/0.py, packages/demo/1.py' in line
    assert 'packages/demo/4.py, +3 more' in line
    assert 'packages/demo/5.py' not in line
