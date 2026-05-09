"""Tests for root entrypoint bootstrap runtime."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
import tempfile
from pathlib import Path
from typing import Dict

import pytest

import repo_path_bootstrap as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.repo.runtime.entrypoints.bootstrap._support import (
    write_package_topology,
)
from tests.unit.di_effect_tooling.repo.runtime.entrypoints.bootstrap._support import (
    write_repo_markers,
)

# ============================================================================
# Test Data
# ============================================================================

main_module = sys.modules['__main__']

# ============================================================================
# Private Helpers
# ============================================================================


def _write_entrypoint_repo_root(repo_root: Path) -> None:
    """Create minimal markers for one direct-entrypoint bootstrap test repo."""
    write_repo_markers(repo_root)
    (repo_root / 'repo_path_bootstrap.py').write_text('# marker\n', encoding='utf-8')


def _command_surface_path(repo_root: Path, *parts: str) -> Path:
    """Return one canonical package command-plane path for bootstrap tests."""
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


def test_resolve_entrypoint_repo_root_finds_nearest_marker(tmp_path: Path) -> None:
    repo_root = tmp_path / 'repo'
    script_path = _command_surface_path(repo_root, 'run', '__main__.py')
    _write_entrypoint_repo_root(repo_root)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('pass\n', encoding='utf-8')

    assert module.resolve_entrypoint_repo_root(script_path) == repo_root.resolve()


def test_resolve_entrypoint_repo_root_raises_when_marker_missing(tmp_path: Path) -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        script_path = _command_surface_path(Path(temp_dir), 'run', '__main__.py')
        script_path.parent.mkdir(parents=True)
        script_path.write_text('pass\n', encoding='utf-8')

        with pytest.raises(RuntimeError, match='Unable to locate repo root'):
            module.resolve_entrypoint_repo_root(script_path)


def test_main_usage_emits_public_di_effect_surface(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = module.main([])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert 'usage: di-effect <command> [args ...]' in captured.out
    assert 'di-effect env doctor' in captured.out
    assert 'python -m repo_path_bootstrap' not in captured.out


def test_bootstrap_entrypoint_adds_repo_root_and_package_src_paths(tmp_path: Path) -> None:
    repo_root = tmp_path / 'repo'
    script_path = _command_surface_path(repo_root, 'run', '__main__.py')
    package_src = repo_root / 'packages' / 'pkg-a' / 'src'
    _write_entrypoint_repo_root(repo_root)
    package_src.mkdir(parents=True)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('pass\n', encoding='utf-8')

    original = list(sys.path)
    try:
        sys.path[:] = ['/external/site-packages']

        resolved = module.bootstrap_entrypoint(script_path)

        assert resolved == repo_root.resolve()
        assert str(repo_root.resolve()) in sys.path
        assert str(package_src.resolve()) in sys.path
    finally:
        sys.path[:] = original


def test_run_module_main_bootstraps_entrypoint_and_dispatches_target_main(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    script_path = Path(
        '/tmp/repo/packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'
    )
    observed: Dict[str, object] = {}

    def _bootstrap_entrypoint(path: Path) -> Path:
        observed['script_path'] = path
        return Path('/tmp/repo')

    def _target_main(*args: object, **kwargs: object) -> int:
        observed['called'] = True
        observed['args'] = args
        observed['kwargs'] = kwargs
        return 9

    def _import_module(name: str) -> TestNamespace:
        observed['target_module'] = name
        return TestNamespace(cli=_target_main)

    monkeypatch.setattr(module, 'bootstrap_entrypoint', _bootstrap_entrypoint)
    monkeypatch.setattr(module, 'import_module', _import_module)

    assert (
        module.run_module_main(
            script_path,
            'pkg.demo',
            ['--demo'],
            main_attr='cli',
            entrypoint_path=script_path,
        )
        == 9
    )
    assert observed == {
        'script_path': script_path.resolve(),
        'target_module': 'pkg.demo',
        'called': True,
        'args': (['--demo'],),
        'kwargs': {'entrypoint_path': script_path},
    }


def test_repo_package_src_paths_uses_topology_keep_order(tmp_path: Path) -> None:
    repo_root = tmp_path / 'repo'
    package_b = repo_root / 'packages' / 'pkg-b' / 'src'
    package_a = repo_root / 'packages' / 'pkg-a' / 'src'
    package_retired = repo_root / 'packages' / 'pkg-retired' / 'src'
    package_b.mkdir(parents=True)
    package_a.mkdir(parents=True)
    package_retired.mkdir(parents=True)
    write_package_topology(repo_root)

    assert module.repo_package_src_paths(repo_root) == [package_b.resolve(), package_a.resolve()]


def test_bootstrap_repo_paths_uses_topology_keep_order_and_skips_folded_packages(
    tmp_path: Path,
) -> None:
    repo_root = tmp_path / 'repo'
    package_b = repo_root / 'packages' / 'pkg-b' / 'src'
    package_a = repo_root / 'packages' / 'pkg-a' / 'src'
    package_retired = repo_root / 'packages' / 'pkg-retired' / 'src'
    package_b.mkdir(parents=True)
    package_a.mkdir(parents=True)
    package_retired.mkdir(parents=True)
    write_package_topology(repo_root)

    original = list(sys.path)
    try:
        sys.path[:] = ['/external/site-packages']

        module.bootstrap_repo_paths(repo_root)

        assert str(package_retired.resolve()) not in sys.path
        assert sys.path.index(str(package_a.resolve())) < sys.path.index(str(package_b.resolve()))
    finally:
        sys.path[:] = original


def test_bootstrap_repo_paths_routes_pycache_to_var_cache(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = tmp_path / 'repo'
    repo_root.mkdir(parents=True)
    target = repo_root / 'var' / 'cache' / 'pycache'
    original = list(sys.path)
    try:
        sys.path[:] = ['/external/site-packages']
        monkeypatch.delenv(module._PYCACHE_ENV, raising=False)  # noqa: SLF001
        monkeypatch.delenv(module._PYTHONDONTWRITEBYTECODE_ENV, raising=False)  # noqa: SLF001
        monkeypatch.setattr(sys, 'dont_write_bytecode', False)
        if hasattr(sys, 'pycache_prefix'):
            monkeypatch.setattr(sys, 'pycache_prefix', '')

        module.bootstrap_repo_paths(repo_root)

        if sys.version_info >= (3, 14):
            assert sys.dont_write_bytecode is True
            assert os.environ[module._PYTHONDONTWRITEBYTECODE_ENV] == '1'  # noqa: SLF001
            return
        assert os.environ[module._PYCACHE_ENV] == str(target)  # noqa: SLF001
        assert target.is_dir()
        assert sys.dont_write_bytecode is False
        assert sys.pycache_prefix == str(target)
    finally:
        sys.path[:] = original


def test_is_transient_root_pycache_accepts_startup_bytecode_only(tmp_path: Path) -> None:
    pycache_dir = tmp_path / '__pycache__'
    pycache_dir.mkdir()
    (pycache_dir / 'sitecustomize.cpython-312.pyc').write_bytes(b'pyc')
    (pycache_dir / 'repo_path_bootstrap.cpython-312.pyc').write_bytes(b'pyc')

    assert module.is_transient_root_pycache(pycache_dir) is True


def test_cleanup_root_pycache_removes_transient_startup_bytecode_only(tmp_path: Path) -> None:
    pycache_dir = tmp_path / '__pycache__'
    pycache_dir.mkdir()
    (pycache_dir / 'sitecustomize.cpython-312.pyc').write_bytes(b'pyc')
    (pycache_dir / 'repo_path_bootstrap.cpython-312.pyc').write_bytes(b'pyc')
    survivor = pycache_dir / 'unexpected.pyc'
    survivor.write_bytes(b'pyc')

    removed = module.cleanup_root_pycache(tmp_path)

    assert removed is True
    assert not (pycache_dir / 'sitecustomize.cpython-312.pyc').exists()
    assert not (pycache_dir / 'repo_path_bootstrap.cpython-312.pyc').exists()
    assert survivor.exists()
    assert pycache_dir.exists()


def test_cleanup_root_pycache_remove_all_removes_root_cache_dir(tmp_path: Path) -> None:
    pycache_dir = tmp_path / '__pycache__'
    pycache_dir.mkdir()
    (pycache_dir / 'unexpected.pyc').write_bytes(b'pyc')

    removed = module.cleanup_root_pycache(tmp_path, remove_all=True)

    assert removed is True
    assert not pycache_dir.exists()


def test_bootstrap_entrypoint_drops_script_parent_to_avoid_dependency_shadowing(
    tmp_path: Path,
) -> None:
    repo_root = tmp_path / 'repo'
    script_path = _command_surface_path(repo_root, 'generate', 'demo.py')
    package_src = repo_root / 'packages' / 'pkg-a' / 'src'
    script_parent = script_path.parent.resolve()
    _write_entrypoint_repo_root(repo_root)
    package_src.mkdir(parents=True)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('pass\n', encoding='utf-8')

    original = list(sys.path)
    try:
        sys.path[:] = [str(script_parent), '/external/site-packages']

        resolved = module.bootstrap_entrypoint(script_path)

        assert resolved == repo_root.resolve()
        assert str(script_parent) not in sys.path
        assert str(repo_root.resolve()) in sys.path
        assert str(package_src.resolve()) in sys.path
    finally:
        sys.path[:] = original


def test_bootstrap_entrypoint_handoffs_direct_path_execution_to_ready_host_env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = tmp_path / 'repo'
    script_path = _command_surface_path(repo_root, 'run', 'demo.py')
    _write_entrypoint_repo_root(repo_root)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('pass\n', encoding='utf-8')

    captured: Dict[str, str] = {}
    original = list(sys.path)
    try:
        sys.path[:] = ['/external/site-packages']
        monkeypatch.delenv(module._HOST_ENV_HANDOFF_ENV, raising=False)  # noqa: SLF001
        monkeypatch.delenv(module._DISABLE_HOST_ENV_HANDOFF_ENV, raising=False)  # noqa: SLF001
        monkeypatch.setattr(main_module, '__spec__', None, raising=False)
        monkeypatch.setattr(main_module, '__file__', str(script_path), raising=False)
        monkeypatch.setattr(sys, 'argv', [str(script_path), '--help'])
        monkeypatch.setattr(sys, 'executable', '/usr/bin/python3')
        monkeypatch.setattr(
            module,
            '_load_host_env_status',
            lambda _root: TestNamespace(ready=True, python_path='/tmp/host-env/bin/python'),
        )  # noqa: SLF001
        monkeypatch.setattr(
            module,
            '_exec_entrypoint_in_host_env',
            lambda python_path: captured.setdefault('python_path', python_path),
        )  # noqa: SLF001

        resolved = module.bootstrap_entrypoint(script_path)

        assert resolved == repo_root.resolve()
        assert captured == {'python_path': '/tmp/host-env/bin/python'}
    finally:
        sys.path[:] = original


def test_bootstrap_entrypoint_skips_handoff_for_runpy_import_contract(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = tmp_path / 'repo'
    script_path = _command_surface_path(repo_root, 'run', 'demo.py')
    _write_entrypoint_repo_root(repo_root)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('pass\n', encoding='utf-8')

    original = list(sys.path)
    try:
        sys.path[:] = ['/external/site-packages']
        monkeypatch.delenv(module._HOST_ENV_HANDOFF_ENV, raising=False)  # noqa: SLF001
        monkeypatch.delenv(module._DISABLE_HOST_ENV_HANDOFF_ENV, raising=False)  # noqa: SLF001
        monkeypatch.setattr(main_module, '__spec__', None, raising=False)
        monkeypatch.delattr(main_module, '__file__', raising=False)
        monkeypatch.setattr(sys, 'argv', [str(script_path), '--help'])
        monkeypatch.setattr(
            module,
            '_load_host_env_status',
            lambda _root: (_ for _ in ()).throw(AssertionError('handoff should be skipped')),
        )  # noqa: SLF001

        resolved = module.bootstrap_entrypoint(script_path)

        assert resolved == repo_root.resolve()
    finally:
        sys.path[:] = original


def test_bootstrap_entrypoint_skips_handoff_for_module_execution(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = tmp_path / 'repo'
    script_path = _command_surface_path(repo_root, 'run', 'demo.py')
    _write_entrypoint_repo_root(repo_root)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('pass\n', encoding='utf-8')

    original = list(sys.path)
    try:
        sys.path[:] = ['/external/site-packages']
        monkeypatch.delenv(module._HOST_ENV_HANDOFF_ENV, raising=False)  # noqa: SLF001
        monkeypatch.delenv(module._DISABLE_HOST_ENV_HANDOFF_ENV, raising=False)  # noqa: SLF001
        monkeypatch.setattr(main_module, '__spec__', object(), raising=False)
        monkeypatch.setattr(sys, 'argv', [str(script_path), '--help'])
        monkeypatch.setattr(
            module,
            '_load_host_env_status',
            lambda _root: (_ for _ in ()).throw(AssertionError('handoff should be skipped')),
        )  # noqa: SLF001

        resolved = module.bootstrap_entrypoint(script_path)

        assert resolved == repo_root.resolve()
    finally:
        sys.path[:] = original


def test_bootstrap_entrypoint_skips_handoff_for_import_only_execution(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = tmp_path / 'repo'
    script_path = _command_surface_path(repo_root, 'run', 'demo.py')
    _write_entrypoint_repo_root(repo_root)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('pass\n', encoding='utf-8')

    original = list(sys.path)
    try:
        sys.path[:] = ['/external/site-packages']
        monkeypatch.delenv(module._HOST_ENV_HANDOFF_ENV, raising=False)  # noqa: SLF001
        monkeypatch.delenv(module._DISABLE_HOST_ENV_HANDOFF_ENV, raising=False)  # noqa: SLF001
        monkeypatch.setattr(main_module, '__spec__', None, raising=False)
        monkeypatch.setattr(sys, 'argv', ['-c'])
        monkeypatch.setattr(
            module,
            '_load_host_env_status',
            lambda _root: (_ for _ in ()).throw(AssertionError('handoff should be skipped')),
        )  # noqa: SLF001

        resolved = module.bootstrap_entrypoint(script_path)

        assert resolved == repo_root.resolve()
    finally:
        sys.path[:] = original


@pytest.mark.parametrize(
    'rel_path',
    [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/__main__.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/__main__.py',
    ],
)
def test_bootstrap_entrypoint_skips_handoff_for_host_env_bootstrap_surfaces(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    rel_path: str,
) -> None:
    repo_root = tmp_path / 'repo'
    script_path = repo_root / rel_path
    _write_entrypoint_repo_root(repo_root)
    script_path.parent.mkdir(parents=True)
    script_path.write_text('pass\n', encoding='utf-8')

    original = list(sys.path)
    try:
        sys.path[:] = ['/external/site-packages']
        monkeypatch.delenv(module._HOST_ENV_HANDOFF_ENV, raising=False)  # noqa: SLF001
        monkeypatch.delenv(module._DISABLE_HOST_ENV_HANDOFF_ENV, raising=False)  # noqa: SLF001
        monkeypatch.setattr(main_module, '__spec__', None, raising=False)
        monkeypatch.setattr(main_module, '__file__', str(script_path), raising=False)
        monkeypatch.setattr(sys, 'argv', [str(script_path), '--help'])
        monkeypatch.setattr(
            module,
            '_load_host_env_status',
            lambda _root: (_ for _ in ()).throw(AssertionError('handoff should be skipped')),
        )  # noqa: SLF001

        resolved = module.bootstrap_entrypoint(script_path)

        assert resolved == repo_root.resolve()
    finally:
        sys.path[:] = original


def test_exec_entrypoint_in_host_env_sets_recursion_guard(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: Dict[str, object] = {}
    monkeypatch.setattr(
        sys,
        'argv',
        ['packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py', '--help'],
    )
    monkeypatch.delenv(module._HOST_ENV_HANDOFF_ENV, raising=False)  # noqa: SLF001
    monkeypatch.setattr(
        module.os,
        'execve',
        lambda path, argv, env: captured.update(path=path, argv=argv, env=env),
    )

    module._exec_entrypoint_in_host_env('/tmp/host-env/bin/python')  # noqa: SLF001

    assert captured['path'] == '/tmp/host-env/bin/python'
    assert captured['argv'] == [
        '/tmp/host-env/bin/python',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py',
        '--help',
    ]
    assert captured['env'][module._HOST_ENV_HANDOFF_ENV] == '1'  # noqa: SLF001
