"""Tests for repository root resolution helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

import di_effect_tooling.repo.runtime.paths.root as root_mod
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping

# ============================================================================
# Private Helpers
# ============================================================================


def _make_repo_checkout(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / '.git').write_text('gitdir: worktrees/test\n', encoding='utf-8')
    write_toml_mapping(root / 'pyproject.toml', {'project': {'name': 'di-effect'}})
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    (root / '.config' / 'tooling').mkdir(parents=True, exist_ok=True)
    return root


def _make_root_module_file(root: Path) -> Path:
    module_file = (
        root / 'packages' / 'di-effect-tooling' / 'src' / 'di_effect_tooling' / 'repo' / 'root.py'
    )
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text('# stub\n', encoding='utf-8')
    return module_file


def _make_linked_repo_checkout(root: Path, *, primary_root: Path, worktree_name: str) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    gitdir = primary_root / '.git' / 'worktrees' / worktree_name
    gitdir.mkdir(parents=True, exist_ok=True)
    (root / '.git').write_text(f'gitdir: {gitdir.as_posix()}\n', encoding='utf-8')
    write_toml_mapping(root / 'pyproject.toml', {'project': {'name': 'di-effect'}})
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    (root / '.config' / 'tooling').mkdir(parents=True, exist_ok=True)
    return root


def _make_primary_checkout(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / '.git').mkdir(parents=True, exist_ok=True)
    write_toml_mapping(root / 'pyproject.toml', {'project': {'name': 'di-effect'}})
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    (root / '.config' / 'tooling').mkdir(parents=True, exist_ok=True)
    return root


# ============================================================================
# Tests
# ============================================================================


def test_repo_root_prefers_current_checkout_root(monkeypatch: pytest.MonkeyPatch) -> None:
    original_cwd = Path.cwd()
    with TemporaryDirectory() as temp_dir:
        temp_root = Path(temp_dir)
        canonical_root = _make_repo_checkout(temp_root / 'canonical')
        checkout_root = _make_repo_checkout(temp_root / 'checkout')
        nested = (
            checkout_root
            / 'packages'
            / 'di-effect-tooling'
            / 'src'
            / 'di_effect_tooling'
            / 'repo'
            / 'commands'
        )
        nested.mkdir(parents=True, exist_ok=True)
        monkeypatch.chdir(nested)
        monkeypatch.setattr(root_mod, '__file__', str(_make_root_module_file(canonical_root)))

        assert root_mod.repo_root() == checkout_root.resolve()
        monkeypatch.chdir(original_cwd)


def test_repo_root_falls_back_to_package_checkout_outside_repo(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_cwd = Path.cwd()
    with TemporaryDirectory() as temp_dir:
        temp_root = Path(temp_dir)
        canonical_root = _make_repo_checkout(temp_root / 'canonical')
        outside = temp_root / 'outside'
        outside.mkdir(parents=True, exist_ok=True)
        monkeypatch.chdir(outside)
        monkeypatch.setattr(root_mod, '__file__', str(_make_root_module_file(canonical_root)))

        assert root_mod.repo_root() == canonical_root.resolve()
        monkeypatch.chdir(original_cwd)


def test_resolve_primary_checkout_root_uses_primary_checkout_for_linked_worktree(
    tmp_path: Path,
) -> None:
    primary_root = _make_primary_checkout(tmp_path / 'primary')
    linked_root = _make_linked_repo_checkout(
        tmp_path / 'linked',
        primary_root=primary_root,
        worktree_name='linked',
    )

    resolved = root_mod.resolve_primary_checkout_root(linked_root)

    assert resolved == primary_root.resolve()
