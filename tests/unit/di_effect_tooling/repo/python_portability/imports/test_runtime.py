"""Tests for portability-import runtime orchestration."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.contracts.imports.portability as portability_imports_policy
import di_effect_tooling.repo.python_portability.imports.runtime as runtime_module
from tests._factories import write_text_fixture

# ============================================================================
# Test Data
# ============================================================================

CHECK_ENTRYPOINT = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/check_portability_imports.py'
)
COMMAND_SAFE_TARGET = Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/safe.py')
COMMAND_BAD_TARGET = Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/bad.py')

# ============================================================================
# Private Helpers
# ============================================================================


def _write_pyproject(package_dir: Path, dependencies: str) -> Path:
    return write_text_fixture(
        package_dir / 'pyproject.toml',
        '\n'.join(
            [
                '[project]',
                'name = "pkg-demo"',
                'version = "0.1.0"',
                'dependencies = [',
                dependencies,
                ']',
                '',
            ]
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_check_result_rejects_typing_extensions_import_without_dependency_gate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    package_file = package_dir / 'src' / 'pkg_demo' / 'protocols.py'
    _write_pyproject(package_dir, '')
    write_text_fixture(
        package_file,
        'from typing_extensions import Protocol\n\nclass Demo(Protocol):\n    pass\n',
    )

    monkeypatch.setattr(runtime_module, 'package_src_paths', lambda _root: [package_dir / 'src'])

    result = runtime_module.collect_portability_import_check_result(
        tmp_path,
        None,
        script_path=tmp_path / CHECK_ENTRYPOINT,
    )

    assert result.cache_hit is False
    assert result.violations == ((package_file, 1, 'from typing_extensions import Protocol'),)
    assert result.disallowed_portability_module_paths == ()
    assert result.dependency_violations == ()


def test_collect_check_result_allows_githooks_extra_path_imports_in_py312_epoch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / '.githooks' / 'hook.py',
        'import attrs\n',
    )

    monkeypatch.setattr(runtime_module, 'package_src_paths', lambda _root: [])

    result = runtime_module.collect_portability_import_check_result(
        tmp_path,
        None,
        script_path=tmp_path / CHECK_ENTRYPOINT,
    )

    assert result.violations == ()
    assert result.disallowed_portability_module_paths == ()
    assert result.dependency_violations == ()


def test_collect_check_result_allows_githooks_dataclasses_import_in_py312_epoch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / '.githooks' / 'hook.py',
        'from dataclasses import dataclass\n',
    )

    monkeypatch.setattr(runtime_module, 'package_src_paths', lambda _root: [])

    result = runtime_module.collect_portability_import_check_result(
        tmp_path,
        None,
        script_path=tmp_path / CHECK_ENTRYPOINT,
    )

    assert result.violations == ()
    assert result.disallowed_portability_module_paths == ()
    assert result.dependency_violations == ()


def test_collect_check_result_allows_root_conftest_extra_path_imports_in_py312_epoch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / 'conftest.py',
        'import attrs\n',
    )

    monkeypatch.setattr(runtime_module, 'package_src_paths', lambda _root: [])

    result = runtime_module.collect_portability_import_check_result(
        tmp_path,
        None,
        script_path=tmp_path / CHECK_ENTRYPOINT,
    )

    assert result.violations == ()
    assert result.disallowed_portability_module_paths == ()
    assert result.dependency_violations == ()


def test_collect_check_result_scopes_to_requested_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / COMMAND_SAFE_TARGET,
        'from pathlib import Path\n\nVALUE = Path.cwd()\n',
    )
    write_text_fixture(
        tmp_path / COMMAND_BAD_TARGET,
        'import attrs\n',
    )

    monkeypatch.setattr(runtime_module, 'package_src_paths', lambda _root: [])

    result = runtime_module.collect_portability_import_check_result(
        tmp_path,
        [COMMAND_SAFE_TARGET],
        script_path=tmp_path / CHECK_ENTRYPOINT,
    )

    assert result.violations == ()
    assert result.disallowed_portability_module_paths == ()
    assert result.dependency_violations == ()


def test_collect_check_result_rejects_declared_typing_extensions_dependency(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    package_file = package_dir / 'src' / 'pkg_demo' / 'protocols.py'
    _write_pyproject(package_dir, '  "typing-extensions>=4.0",')
    write_text_fixture(
        package_file,
        'from typing_extensions import Protocol\n\nclass Demo(Protocol):\n    pass\n',
    )

    monkeypatch.setattr(runtime_module, 'package_src_paths', lambda _root: [package_dir / 'src'])

    result = runtime_module.collect_portability_import_check_result(
        tmp_path,
        None,
        script_path=tmp_path / CHECK_ENTRYPOINT,
    )

    assert result.violations == ((package_file, 1, 'from typing_extensions import Protocol'),)
    assert result.disallowed_portability_module_paths == ()
    assert result.dependency_violations == ()


def test_collect_check_result_scoped_package_file_rejects_typing_extensions_import(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    package_file = package_dir / 'src' / 'pkg_demo' / 'protocols.py'
    _write_pyproject(package_dir, '')
    write_text_fixture(
        package_file,
        'from typing_extensions import Protocol\n\nclass Demo(Protocol):\n    pass\n',
    )

    monkeypatch.setattr(runtime_module, 'package_src_paths', lambda _root: [package_dir / 'src'])

    result = runtime_module.collect_portability_import_check_result(
        tmp_path,
        [Path('packages/pkg-demo/src/pkg_demo/protocols.py')],
        script_path=tmp_path / CHECK_ENTRYPOINT,
    )

    assert result.violations == ((package_file, 1, 'from typing_extensions import Protocol'),)
    assert result.disallowed_portability_module_paths == ()
    assert result.dependency_violations == ()
    assert result.targets == (package_file.resolve(),)


def test_collect_check_result_skips_on_cache_hit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    target = write_text_fixture(
        package_dir / 'src' / 'pkg_demo' / 'protocols.py',
        'from typing_extensions import Protocol\n',
    )
    _write_pyproject(package_dir, '  "typing-extensions>=4.0",')

    monkeypatch.setenv(runtime_module.CACHE_ENV, '1')
    monkeypatch.setattr(runtime_module, 'package_src_paths', lambda _root: [package_dir / 'src'])
    monkeypatch.setattr(
        portability_imports_policy,
        'resolve_scan_targets',
        lambda _root, _paths, **_kwargs: [target],
    )
    monkeypatch.setattr(
        portability_imports_policy,
        'compute_portability_repo_state',
        lambda *args, **kwargs: {'head': 'abc', 'dirty': 'def'},
    )
    monkeypatch.setattr(
        runtime_module.workflow_cache,
        'load_cache_entries',
        lambda *args, **kwargs: {
            portability_imports_policy.cache_key([target], root=tmp_path): {
                'fingerprint': 'stale',
                'repo_state': {'head': 'abc', 'dirty': 'def'},
            }
        },
    )
    monkeypatch.setattr(
        runtime_module,
        'collect_scan_violations',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('collect_scan_violations should not run')
        ),
    )
    monkeypatch.setattr(
        runtime_module,
        'find_disallowed_portability_modules',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('find_disallowed_portability_modules should not run')
        ),
    )
    monkeypatch.setattr(
        portability_imports_policy,
        'compute_fingerprint',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('compute_fingerprint should not run on repo-state cache hit')
        ),
    )

    result = runtime_module.collect_portability_import_check_result(
        tmp_path,
        [Path('packages/pkg-demo/src/pkg_demo/protocols.py')],
        script_path=tmp_path / CHECK_ENTRYPOINT,
    )

    assert result.cache_hit is True
    assert result.targets == (target,)
    assert result.violations == ()


def test_collect_check_result_backfills_repo_state_on_fingerprint_cache_hit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    target = write_text_fixture(
        package_dir / 'src' / 'pkg_demo' / 'protocols.py',
        'from typing_extensions import Protocol\n',
    )
    _write_pyproject(package_dir, '  "typing-extensions>=4.0",')
    saved = []

    monkeypatch.setenv(runtime_module.CACHE_ENV, '1')
    monkeypatch.setattr(runtime_module, 'package_src_paths', lambda _root: [package_dir / 'src'])
    monkeypatch.setattr(
        portability_imports_policy,
        'resolve_scan_targets',
        lambda _root, _paths, **_kwargs: [target],
    )
    monkeypatch.setattr(
        portability_imports_policy,
        'compute_portability_repo_state',
        lambda *args, **kwargs: {'head': 'abc', 'dirty': 'def'},
    )
    monkeypatch.setattr(
        portability_imports_policy, 'compute_fingerprint', lambda *args, **kwargs: 'abc'
    )
    monkeypatch.setattr(
        runtime_module.workflow_cache,
        'load_cache_entries',
        lambda *args, **kwargs: {
            portability_imports_policy.cache_key([target], root=tmp_path): {'fingerprint': 'abc'}
        },
    )
    monkeypatch.setattr(
        runtime_module.workflow_cache,
        'save_cache_fingerprint',
        lambda **kwargs: saved.append(kwargs),
    )
    monkeypatch.setattr(
        runtime_module,
        'collect_scan_violations',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('collect_scan_violations should not run')
        ),
    )
    monkeypatch.setattr(
        runtime_module,
        'find_disallowed_portability_modules',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('find_disallowed_portability_modules should not run')
        ),
    )

    result = runtime_module.collect_portability_import_check_result(
        tmp_path,
        [Path('packages/pkg-demo/src/pkg_demo/protocols.py')],
        script_path=tmp_path / CHECK_ENTRYPOINT,
    )

    assert result.cache_hit is True
    assert len(saved) == 1
    assert saved[0]['key'] == portability_imports_policy.cache_key([target], root=tmp_path)
    assert saved[0]['fingerprint'] == 'abc'
    assert saved[0]['extra'] == {'repo_state': {'head': 'abc', 'dirty': 'def'}}


def test_collect_check_result_records_repo_state_for_cold_cache_success(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    target = write_text_fixture(
        package_dir / 'src' / 'pkg_demo' / 'module.py',
        'VALUE = 1\n',
    )
    _write_pyproject(package_dir, '')
    saved = []

    monkeypatch.setenv(runtime_module.CACHE_ENV, '1')
    monkeypatch.setattr(runtime_module, 'package_src_paths', lambda _root: [package_dir / 'src'])
    monkeypatch.setattr(
        portability_imports_policy,
        'resolve_scan_targets',
        lambda _root, _paths, **_kwargs: [target],
    )
    monkeypatch.setattr(
        portability_imports_policy,
        'compute_portability_repo_state',
        lambda *args, **kwargs: {'head': 'abc', 'dirty': 'def'},
    )
    monkeypatch.setattr(
        portability_imports_policy, 'compute_fingerprint', lambda *args, **kwargs: 'abc'
    )
    monkeypatch.setattr(
        runtime_module.workflow_cache,
        'load_cache_entries',
        lambda *args, **kwargs: {},
    )
    monkeypatch.setattr(
        runtime_module.workflow_cache,
        'save_cache_fingerprint',
        lambda **kwargs: saved.append(kwargs),
    )
    monkeypatch.setattr(
        runtime_module,
        'collect_scan_violations',
        lambda *args, **kwargs: ([], []),
    )
    monkeypatch.setattr(
        runtime_module,
        'find_disallowed_portability_modules',
        lambda *args, **kwargs: [],
    )

    result = runtime_module.collect_portability_import_check_result(
        tmp_path,
        [Path('packages/pkg-demo/src/pkg_demo/module.py')],
        script_path=tmp_path / CHECK_ENTRYPOINT,
    )
    runtime_module.persist_portability_import_check_result(result)

    assert result.cache_hit is False
    assert result.repo_state == {'head': 'abc', 'dirty': 'def'}
    assert len(saved) == 1
    assert saved[0]['key'] == portability_imports_policy.cache_key([target], root=tmp_path)
    assert saved[0]['fingerprint'] == 'abc'
    assert saved[0]['extra'] == {'repo_state': {'head': 'abc', 'dirty': 'def'}}


def test_persist_portability_import_check_result_only_saves_after_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    target = Path('packages/pkg-demo/src/pkg_demo/protocols.py')
    saved = []

    monkeypatch.setattr(
        runtime_module.workflow_cache,
        'save_cache_fingerprint',
        lambda **kwargs: saved.append(kwargs),
    )

    runtime_module.persist_portability_import_check_result(
        runtime_module.PortabilityImportCheckResult(
            violations=((target, 1, 'import attrs'),),
            disallowed_portability_module_paths=(),
            dependency_violations=(),
            targets=(target,),
            cache_path=Path('.cache/portability-imports.json'),
            cache_entries={},
            fingerprint='abc',
            repo_state={'head': 'abc', 'dirty': 'def'},
        )
    )

    runtime_module.persist_portability_import_check_result(
        runtime_module.PortabilityImportCheckResult(
            violations=(),
            disallowed_portability_module_paths=(),
            dependency_violations=(),
            targets=(target,),
            cache_path=Path('.cache/portability-imports.json'),
            cache_entries={},
            fingerprint='abc',
            repo_state={'head': 'abc', 'dirty': 'def'},
        )
    )

    assert len(saved) == 1
    assert saved[0]['key'] == portability_imports_policy.cache_key((target,), root=Path())
    assert saved[0]['fingerprint'] == 'abc'
    assert saved[0]['extra'] == {'repo_state': {'head': 'abc', 'dirty': 'def'}}
