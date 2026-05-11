"""Tests for package entrypoint bootstrap runtime."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import sys
from pathlib import Path

import di_effect_tooling.repo.runtime.entrypoints.bootstrap as module
from tests.unit.di_effect_tooling.repo.runtime.entrypoints.bootstrap._support import (
    write_package_topology,
)
from tests.unit.di_effect_tooling.repo.runtime.entrypoints.bootstrap._support import (
    write_repo_markers,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _command_surface_path(repo_root: Path, *parts: str) -> Path:
    """Return one canonical package command-plane path for runtime bootstrap tests."""
    return repo_root.joinpath(
        'packages',
        'di-effect-tooling',
        'src',
        'di_effect_tooling',
        'repo',
        'commands',
        *parts,
    )


# ============================================================================
# Tests
# ============================================================================


def test_bootstrap_repo_paths_is_defined() -> None:
    assert callable(module.bootstrap_repo_paths)


def test_bootstrap_entrypoint_is_defined() -> None:
    assert callable(module.bootstrap_entrypoint)


def test_resolve_pycache_root_returns_repo_cache_dir(tmp_path: Path) -> None:
    assert module.resolve_pycache_root(tmp_path) == tmp_path / 'var' / 'cache' / 'pycache'


def test_add_package_paths_uses_topology_keep_order(tmp_path: Path) -> None:
    (tmp_path / 'packages' / 'pkg-b' / 'src').mkdir(parents=True)
    (tmp_path / 'packages' / 'pkg-a' / 'src').mkdir(parents=True)
    (tmp_path / 'packages' / 'pkg-retired' / 'src').mkdir(parents=True)
    write_package_topology(tmp_path)

    original = list(sys.path)
    try:
        module._add_package_paths(tmp_path)  # noqa: SLF001

        assert str(tmp_path / 'packages' / 'pkg-b' / 'src') in sys.path
        assert str(tmp_path / 'packages' / 'pkg-a' / 'src') in sys.path
        assert str(tmp_path / 'packages' / 'pkg-retired' / 'src') not in sys.path
        assert sys.path.index(str(tmp_path / 'packages' / 'pkg-a' / 'src')) < sys.path.index(
            str(tmp_path / 'packages' / 'pkg-b' / 'src')
        )
    finally:
        sys.path[:] = original


def test_bootstrap_entrypoint_demotes_nested_repo_dirs_below_external_paths(
    tmp_path: Path,
) -> None:
    repo_root = tmp_path / 'repo'
    script_path = _command_surface_path(repo_root, 'generate', 'entry.py')
    script_dir = script_path.parent
    write_repo_markers(repo_root)
    script_dir.mkdir(parents=True)
    script_path.write_text('pass\n', encoding='utf-8')

    external_path = '/virtual/site-packages'
    original = list(sys.path)
    try:
        sys.path[:] = [str(script_dir), external_path]

        resolved = module.bootstrap_entrypoint(script_path, include_packages=False)

        assert resolved == repo_root.resolve()
        assert sys.path.index(str(repo_root.resolve())) < sys.path.index(external_path)
        assert sys.path.index(external_path) < sys.path.index(str(script_dir.resolve()))
    finally:
        sys.path[:] = original


def test_bootstrap_entrypoint_prevents_nested_repo_shadow_packages(tmp_path: Path) -> None:
    repo_root = tmp_path / 'repo'
    external_root = tmp_path / 'external-site'
    script_path = _command_surface_path(repo_root, 'generate', 'entry.py')
    script_dir = script_path.parent
    write_repo_markers(repo_root)
    script_dir.mkdir(parents=True)
    script_path.write_text('pass\n', encoding='utf-8')
    (script_dir / 'shadowedpkg').mkdir()
    (script_dir / 'shadowedpkg' / '__init__.py').write_text('', encoding='utf-8')
    (external_root / 'shadowedpkg').mkdir(parents=True)
    (external_root / 'shadowedpkg' / '__init__.py').write_text('', encoding='utf-8')
    specifiers_path = external_root / 'shadowedpkg' / 'specifiers.py'
    specifiers_path.write_text('VALUE = "external"\n', encoding='utf-8')

    original_path = list(sys.path)
    original_modules = {
        name: sys.modules.pop(name, None) for name in ('shadowedpkg', 'shadowedpkg.specifiers')
    }
    try:
        sys.path[:] = [str(script_dir), str(external_root)]

        module.bootstrap_entrypoint(script_path, include_packages=False)
        importlib.invalidate_caches()
        imported = importlib.import_module('shadowedpkg.specifiers')

        assert Path(imported.__file__).resolve() == specifiers_path.resolve()
        assert sys.path.index(str(external_root.resolve())) < sys.path.index(
            str(script_dir.resolve())
        )
    finally:
        sys.path[:] = original_path
        for name in ('shadowedpkg', 'shadowedpkg.specifiers'):
            sys.modules.pop(name, None)
        for name, loaded in original_modules.items():
            if loaded is not None:
                sys.modules[name] = loaded


def test_bootstrap_repo_paths_returns_repo_root_for_nested_entrypoint_path(
    tmp_path: Path,
) -> None:
    repo_root = tmp_path / 'repo'
    script_path = repo_root / 'tools' / 'demo.py'
    write_repo_markers(repo_root)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('pass\n', encoding='utf-8')

    original = list(sys.path)
    try:
        sys.path[:] = ['/virtual/site-packages']

        resolved = module.bootstrap_repo_paths(script_path, include_packages=False)

        assert resolved == repo_root.resolve()
        assert str(repo_root.resolve()) in sys.path
    finally:
        sys.path[:] = original
