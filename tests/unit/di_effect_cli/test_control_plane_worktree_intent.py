"""Tests for cross-worktree intent projection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_cli.control_plane.state.analysis.control.worktrees.intent as module
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_tooling.repo.task_worktree.primary.status import WorktreeInfo
from tests._namespace import TestNamespace
from tests._task_worktree_fixtures import completed

# ============================================================================
# Tests
# ============================================================================


def test_worktree_intent_projects_current_mutation_disabled_marker(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    checkout = tmp_path / 'di-effect-task-demo'
    checkout.mkdir(parents=True)
    write_json_mapping(
        checkout / 'var' / 'tools' / 'control_plane' / 'MUTATION_DISABLED.json',
        {
            'mutation_disabled': True,
            'reason': 'control-plane init failed',
        },
        ensure_parent=True,
    )
    worktree = WorktreeInfo(
        path=checkout,
        head='abc123',
        branch='task/demo',
        is_detached=False,
        is_bare=False,
        is_primary=False,
    )
    monkeypatch.setattr(module, 'list_git_worktrees', lambda _root: (worktree,))
    monkeypatch.setattr(module, 'git_run', lambda *args, **kwargs: completed(stdout=''))

    payload = module.build_worktree_intent_payload(
        paths=TestNamespace(
            state_root=checkout,
            root=checkout,
            checkout_root=checkout,
            base_dir=None,
        ),
        current_checkout={
            'checkout_root': checkout.as_posix(),
            'primary_root': checkout.as_posix(),
        },
    )

    row = payload['worktrees'][0]
    assert payload['summary']['mutation_disabled_worktrees'] == 1
    assert payload['summary']['current_mutation_disabled_worktrees'] == 1
    assert row['mutation_disabled'] is True
    assert row['mutation_disabled_reason'] == 'control-plane init failed'
    assert row['mutation_disabled_marker'] == 'var/tools/control_plane/MUTATION_DISABLED.json'
    assert (
        row['mutation_disabled_recovery_command'] == module._CONTROL_PLANE_INIT_COMMAND  # noqa: SLF001
    )
