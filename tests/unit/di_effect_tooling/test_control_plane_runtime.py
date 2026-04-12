"""Tests for di_effect_tooling.repo.control_plane_runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.control_plane_runtime as runtime_mod
from di_effect_stdlib.config.loaders.files import write_toml_mapping

# ============================================================================
# Helpers
# ============================================================================


def _make_repo_checkout(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / '.git').mkdir(parents=True, exist_ok=True)
    write_toml_mapping(root / 'pyproject.toml', {'project': {'name': 'di-effect'}})
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    (root / '.config' / 'tooling' / 'agents').mkdir(parents=True, exist_ok=True)
    return root


def _make_linked_repo_checkout(root: Path, *, primary_root: Path, worktree_name: str) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    gitdir = primary_root / '.git' / 'worktrees' / worktree_name
    gitdir.mkdir(parents=True, exist_ok=True)
    (root / '.git').write_text(f'gitdir: {gitdir.as_posix()}\n', encoding='utf-8')
    write_toml_mapping(root / 'pyproject.toml', {'project': {'name': 'di-effect'}})
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    (root / '.config' / 'tooling' / 'agents').mkdir(parents=True, exist_ok=True)
    return root


# ============================================================================
# Tests
# ============================================================================


def test_resolve_control_plane_checkout_root_prefers_current_checkout(tmp_path: Path) -> None:
    checkout_root = _make_repo_checkout(tmp_path / 'checkout')
    nested = checkout_root / 'packages' / 'di-effect-cli'
    nested.mkdir(parents=True, exist_ok=True)

    resolved = runtime_mod.resolve_control_plane_checkout_root(
        start=nested,
        canonical_root_resolver=lambda: tmp_path / 'canonical',
    )

    assert resolved == checkout_root.resolve()


def test_resolve_control_plane_checkout_root_falls_back_to_canonical_root(
    tmp_path: Path,
) -> None:
    canonical_root = _make_repo_checkout(tmp_path / 'canonical')
    outside = tmp_path / 'outside'
    outside.mkdir(parents=True, exist_ok=True)

    resolved = runtime_mod.resolve_control_plane_checkout_root(
        start=outside,
<<<<<<< HEAD
||||||| cdf0a5b61
=======
        checkout_root_resolver=lambda _: outside,
>>>>>>> dev
        canonical_root_resolver=lambda: canonical_root,
    )

    assert resolved == canonical_root.resolve()


def test_resolve_control_plane_state_root_uses_primary_checkout_for_linked_worktree(
    tmp_path: Path,
) -> None:
    primary_root = _make_repo_checkout(tmp_path / 'primary')
    linked_root = _make_linked_repo_checkout(
        tmp_path / 'linked',
        primary_root=primary_root,
        worktree_name='linked',
    )

    resolved = runtime_mod.resolve_control_plane_state_root(linked_root)

    assert resolved == primary_root.resolve()


def test_resolve_primary_checkout_root_uses_primary_checkout_for_linked_worktree(
    tmp_path: Path,
) -> None:
    primary_root = _make_repo_checkout(tmp_path / 'primary')
    linked_root = _make_linked_repo_checkout(
        tmp_path / 'linked',
        primary_root=primary_root,
        worktree_name='linked',
    )

    resolved = runtime_mod.resolve_primary_checkout_root(linked_root)

    assert resolved == primary_root.resolve()


def test_resolve_control_plane_state_root_prefers_current_root_when_provided(
    tmp_path: Path,
) -> None:
    primary_root = _make_repo_checkout(tmp_path / 'primary')
    linked_root = _make_linked_repo_checkout(
        tmp_path / 'linked',
        primary_root=primary_root,
        worktree_name='linked',
    )

    resolved = runtime_mod.resolve_control_plane_state_root(
        primary_root,
        current_root=linked_root,
    )

    assert resolved == primary_root.resolve()


def test_resolve_agents_runtime_dir_uses_shared_primary_state_root(tmp_path: Path) -> None:
    primary_root = _make_repo_checkout(tmp_path / 'primary')
    linked_root = _make_linked_repo_checkout(
        tmp_path / 'linked',
        primary_root=primary_root,
        worktree_name='linked',
    )

    resolved = runtime_mod.resolve_agents_runtime_dir(
        primary_root,
        current_root=linked_root,
    )

    assert resolved == primary_root / 'var' / 'tools' / 'agents'


def test_resolve_agents_runtime_dir_respects_agents_dir_override(
    monkeypatch,
    tmp_path: Path,
) -> None:
    shared_agents_dir = tmp_path / 'shared-agents'
    monkeypatch.setenv('AGENTS_DIR', str(shared_agents_dir))

    resolved = runtime_mod.resolve_agents_runtime_dir(tmp_path / 'checkout')

    assert resolved == shared_agents_dir
