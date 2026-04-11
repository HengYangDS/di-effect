"""Tests for di_effect_tooling.repo.control_plane_runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.repo.control_plane_runtime as runtime_module
import di_effect_tooling.repo.task_execution_store as task_execution_store

# ============================================================================
# Tests
# ============================================================================


def test_resolve_agents_runtime_dir_uses_relative_agents_dir_from_primary_root(
    monkeypatch,
    tmp_path: Path,
) -> None:
    primary_root = (tmp_path / 'primary').resolve()
    linked_root = (tmp_path / 'linked').resolve()
    monkeypatch.setattr(
        runtime_module,
        'evaluate_primary_worktree_branch',
        lambda *args, **kwargs: SimpleNamespace(
            primary_worktree=SimpleNamespace(path=primary_root),
        ),
    )

    resolved = runtime_module.resolve_agents_runtime_dir(
        linked_root,
        current_root=linked_root,
        env={'AGENTS_DIR': 'runtime/agents'},
    )

    assert resolved == (primary_root / 'runtime' / 'agents').resolve()


def test_execution_registry_paths_honor_agents_dir_override(monkeypatch, tmp_path: Path) -> None:
    agents_dir = (tmp_path / 'runtime' / 'agents').resolve()
    monkeypatch.setattr(
        task_execution_store,
        'resolve_agents_runtime_dir',
        lambda *args, **kwargs: agents_dir,
    )

    assert task_execution_store.execution_registry_path(tmp_path) == agents_dir / 'executions.json'
    assert task_execution_store.execution_registry_lock_path(tmp_path) == agents_dir / '.lock'
