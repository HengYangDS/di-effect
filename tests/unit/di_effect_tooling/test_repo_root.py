"""Tests for repository root resolution helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from tempfile import TemporaryDirectory

import di_effect_tooling.repo.root as root_mod

# ============================================================================
# Helpers
# ============================================================================


def _make_repo_checkout(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / '.git').write_text('gitdir: worktrees/test\n', encoding='utf-8')
    (root / 'pyproject.toml').write_text('[project]\nname = "di-effect"\n', encoding='utf-8')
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


# ============================================================================
# Tests
# ============================================================================


def test_repo_root_prefers_current_checkout_root(monkeypatch):
    original_cwd = Path.cwd()
    with TemporaryDirectory() as temp_dir:
        temp_root = Path(temp_dir)
        canonical_root = _make_repo_checkout(temp_root / 'canonical')
        checkout_root = _make_repo_checkout(temp_root / 'checkout')
        nested = checkout_root / 'scripts' / 'run'
        nested.mkdir(parents=True, exist_ok=True)
        monkeypatch.chdir(nested)
        monkeypatch.setattr(root_mod, '__file__', str(_make_root_module_file(canonical_root)))
        try:
            assert root_mod.repo_root().samefile(checkout_root)
        finally:
            monkeypatch.chdir(original_cwd)


def test_repo_root_falls_back_to_package_checkout_outside_repo(monkeypatch):
    original_cwd = Path.cwd()
    with TemporaryDirectory() as temp_dir:
        temp_root = Path(temp_dir)
        canonical_root = _make_repo_checkout(temp_root / 'canonical')
        outside = temp_root / 'outside'
        outside.mkdir(parents=True, exist_ok=True)
        monkeypatch.chdir(outside)
        monkeypatch.setattr(root_mod, '__file__', str(_make_root_module_file(canonical_root)))
        try:
            assert root_mod.repo_root().samefile(canonical_root)
        finally:
            monkeypatch.chdir(original_cwd)
