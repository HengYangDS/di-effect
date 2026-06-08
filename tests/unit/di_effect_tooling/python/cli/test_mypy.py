"""Tests for the package-owned mypy runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.python.cli.mypy.cache as mypy_cache
import di_effect_tooling.python.cli.mypy.control as run_mypy
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.workflow.caching.scoped_batch_cache import compute_target_cache_key
from tests._factories import default_args
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file
from tests._tooling_reporting_support import capture_check_skips

# ============================================================================
# Test Data
# ============================================================================

_MYPY_ARG_DEFAULTS = {'paths': None, 'daemon': False}

# ============================================================================
# Private Helpers
# ============================================================================


def _cache_key(*targets: str) -> str:
    """Return the canonical scoped-cache key for one target batch."""
    return compute_target_cache_key(targets)


def _write_cache(root: Path, entries: object) -> Path:
    cache_path = root / run_mypy.DEFAULT_CACHE_PATH
    write_json_mapping_file(
        cache_path,
        {'version': run_mypy.CACHE_VERSION, 'entries': entries},
        sort_keys=False,
        ensure_parent=True,
    )
    return cache_path


def _read_cache(root: Path) -> object:
    return load_json_mapping_file(root / run_mypy.DEFAULT_CACHE_PATH)


# ============================================================================
# Tests
# ============================================================================


def test_preferred_env_names_start_at_python312() -> None:
    assert run_mypy._PREFERRED_ENV_NAMES == ('py312', 'py313', 'py314')  # noqa: SLF001


def test_run_mypy_includes_python_version_flag(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}

    def _fake_run(  # noqa: ANN001
        command: object,
        cwd: object = None,
        env: object = None,
        **kwargs: object,
    ) -> object:
        captured['command'] = list(command)
        captured['cwd'] = cwd
        captured['env'] = dict(env or {})
        captured['kwargs'] = dict(kwargs)

        class _Result:
            returncode = 0
            stdout = 'Success: no issues found\n'
            stderr = ''

        return _Result()

    monkeypatch.setattr(run_mypy, 'run_command', _fake_run)
    code = run_mypy._run_mypy(  # noqa: SLF001
        tmp_path,
        {'PYTHONPATH': '/workspace'},
        Path('/usr/local/bin/python'),
        ['packages/demo.py'],
        use_daemon=False,
        python_version=(3, 8),
    )
    assert code == 0
    assert captured['command'] == [
        '/usr/local/bin/python',
        '-m',
        'mypy',
        '--no-incremental',
        '--python-version',
        '3.8',
        '--no-warn-unused-configs',
        'packages/demo.py',
    ]
    assert captured['kwargs'] == {}


def test_run_mypy_uses_policy_cache_as_incremental_owner(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Direct mypy execution disables mypy's parallel incremental cache."""
    calls = []

    class _Result:
        returncode = 0

    def _fake_run(command: object, **_kwargs: object) -> object:
        calls.append(list(command))
        return _Result()

    monkeypatch.setattr(run_mypy, 'run_command', _fake_run)

    code = run_mypy._run_mypy(  # noqa: SLF001
        tmp_path,
        {},
        Path('/usr/local/bin/python'),
        ['packages/demo.py'],
        use_daemon=False,
        python_version=(3, 8),
    )

    assert code == 0
    assert calls == [
        [
            '/usr/local/bin/python',
            '-m',
            'mypy',
            '--no-incremental',
            '--python-version',
            '3.8',
            '--no-warn-unused-configs',
            'packages/demo.py',
        ],
    ]


def test_resolve_default_targets_uses_changed_package_python_files_only(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    package_file = tmp_path / 'packages' / 'demo' / 'src' / 'di_effect_demo' / 'api.py'
    outside_file = tmp_path / 'docs' / 'demo.py'
    test_file = tmp_path / 'tests' / 'unit' / 'test_demo.py'
    package_file.parent.mkdir(parents=True, exist_ok=True)
    outside_file.parent.mkdir(parents=True, exist_ok=True)
    test_file.parent.mkdir(parents=True, exist_ok=True)
    package_file.write_text('VALUE = 1\n', encoding='utf-8')
    outside_file.write_text('VALUE = 1\n', encoding='utf-8')
    test_file.write_text('VALUE = 1\n', encoding='utf-8')
    monkeypatch.setattr(
        run_mypy.python_targets,
        'git_changed_files',
        lambda _root, base, head: [
            'packages/demo/src/di_effect_demo/api.py',
            'docs/demo.py',
            'tests/unit/test_demo.py',
            'docs/guide.md',
        ],
    )

    targets = run_mypy._resolve_default_targets(tmp_path)  # noqa: SLF001

    assert targets == [
        'packages/demo/src/di_effect_demo/api.py',
    ]


def test_run_mypy_targets_batches_changed_files_by_package(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = []

    def _fake_run(
        _root: object,
        _env: object,
        _python_exe: object,
        targets: object,
        *,
        use_daemon: object,
        python_version: object,  # noqa: ANN001
    ) -> int:
        calls.append((list(targets), use_daemon, python_version))
        return 0

    monkeypatch.setattr(run_mypy, '_run_mypy', _fake_run)

    code = run_mypy._run_mypy_targets(  # noqa: SLF001
        tmp_path,
        {},
        Path('/usr/bin/python'),
        [
            'packages/di-effect-cli/src/di_effect_cli/app.py',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/defaults.py',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/more.py',
        ],
        use_daemon=False,
        python_version=(3, 8),
    )

    assert code == 0
    assert calls == [
        (
            ['packages/di-effect-cli/src/di_effect_cli/app.py'],
            False,
            (3, 8),
        ),
        (
            [
                'packages/di-effect-tooling/src/di_effect_tooling/repo/defaults.py',
                'packages/di-effect-tooling/src/di_effect_tooling/repo/more.py',
            ],
            False,
            (3, 8),
        ),
    ]


def test_run_skips_on_cache_hit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    current_python = tmp_path / 'python.exe'
    module_file = tmp_path / 'mypy' / '__init__.py'
    target = 'packages/demo/src/di_effect_demo/api.py'
    target_file = tmp_path / target

    current_python.write_text('', encoding='utf-8')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text('__version__ = "1.0"\n', encoding='utf-8')
    target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text('VALUE: int = 1\n', encoding='utf-8')
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'mypy': {'python_version': '3.12'}}})

    monkeypatch.setenv(run_mypy.CACHE_ENV, '1')
    monkeypatch.setattr(run_mypy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_mypy, '_load_target', lambda _root: '3.12')
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy, '_probe_mypy', lambda _python_exe: None)
    monkeypatch.setattr(run_mypy, 'apply_pythonpath', dict)
    monkeypatch.setattr(run_mypy, '_resolve_default_targets', lambda _root: [target])
    monkeypatch.setattr(run_mypy, '_resolve_targets', lambda _root, _paths: [])
    monkeypatch.setattr(run_mypy, '_add_warning_filter', lambda _env, _filter_spec: None)
    monkeypatch.setattr(run_mypy, '_ensure_mypy_path', lambda _env: None)
    monkeypatch.setattr(run_mypy, '_resolve_daemon', lambda _daemon, _targets: False)
    monkeypatch.setattr(run_mypy, '_current_mypy_module_path', lambda _python_exe: module_file)

    fingerprint = run_mypy._compute_fingerprint(  # noqa: SLF001
        tmp_path,
        [target],
        python_exe=current_python,
        python_version=(3, 12),
        env={},
    )
    _write_cache(tmp_path, {_cache_key(target): {'fingerprint': fingerprint}})
    messages = capture_check_skips(monkeypatch, run_mypy)
    monkeypatch.setattr(
        run_mypy,
        '_run_mypy_batches',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('_run_mypy_batches should not run on cache hit')
        ),
    )

    code = run_mypy.run(default_args(_MYPY_ARG_DEFAULTS))

    assert code == 0
    assert messages == ['Mypy skipped: cache hit.']


def test_run_skips_on_cache_hit_with_discovered_python312_context(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    current_python = tmp_path / 'python.exe'
    module_file = tmp_path / 'mypy' / '__init__.py'
    target = 'packages/demo/src/di_effect_demo/api.py'
    target_file = tmp_path / target

    current_python.write_text('', encoding='utf-8')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text('__version__ = "1.0"\\n', encoding='utf-8')
    target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text('VALUE: int = 1\\n', encoding='utf-8')
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'mypy': {'python_version': '3.12'}}})

    monkeypatch.setenv(run_mypy.CACHE_ENV, '1')
    monkeypatch.setattr(run_mypy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_mypy, '_load_target', lambda _root: '3.12')
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy, '_iter_candidate_python_paths', lambda: iter([current_python]))
    monkeypatch.setattr(run_mypy, '_probe_mypy', lambda _python_exe: None)
    monkeypatch.setattr(run_mypy, 'apply_pythonpath', dict)
    monkeypatch.setattr(run_mypy, '_resolve_default_targets', lambda _root: [target])
    monkeypatch.setattr(run_mypy, '_resolve_targets', lambda _root, _paths: [])
    monkeypatch.setattr(run_mypy, '_add_warning_filter', lambda _env, _filter_spec: None)
    monkeypatch.setattr(run_mypy, '_ensure_mypy_path', lambda _env: None)
    monkeypatch.setattr(run_mypy, '_resolve_daemon', lambda _daemon, _targets: False)
    monkeypatch.setattr(run_mypy, '_current_mypy_module_path', lambda _python_exe: module_file)

    fingerprint = run_mypy._compute_fingerprint(  # noqa: SLF001
        tmp_path,
        [target],
        python_exe=current_python,
        python_version=(3, 12),
        env={},
    )
    _write_cache(tmp_path, {_cache_key(target): {'fingerprint': fingerprint}})
    messages = capture_check_skips(monkeypatch, run_mypy)
    monkeypatch.setattr(
        run_mypy,
        '_run_mypy_batches',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('_run_mypy_batches should not run on cache hit')
        ),
    )

    code = run_mypy.run(default_args(_MYPY_ARG_DEFAULTS))

    assert code == 0
    assert messages == ['Mypy skipped: cache hit.']


def test_run_skips_full_config_cache_hit_without_explicit_targets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    current_python = tmp_path / 'python.exe'
    module_file = tmp_path / 'mypy' / '__init__.py'
    target = 'packages/demo/src/di_effect_demo/api.py'
    target_file = tmp_path / target

    current_python.write_text('', encoding='utf-8')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text('__version__ = "1.0"\n', encoding='utf-8')
    target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text('VALUE: int = 1\n', encoding='utf-8')
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {'tool': {'mypy': {'python_version': '3.12', 'files': ['packages/demo/src']}}},
    )

    monkeypatch.setenv(run_mypy.CACHE_ENV, '1')
    monkeypatch.setattr(run_mypy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_mypy, '_load_target', lambda _root: '3.12')
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy, '_probe_mypy', lambda _python_exe: None)
    monkeypatch.setattr(run_mypy, 'apply_pythonpath', dict)
    monkeypatch.setattr(run_mypy, '_resolve_default_targets', lambda _root: [])
    monkeypatch.setattr(run_mypy, '_resolve_targets', lambda _root, _paths: [])
    monkeypatch.setattr(run_mypy, '_add_warning_filter', lambda _env, _filter_spec: None)
    monkeypatch.setattr(run_mypy, '_ensure_mypy_path', lambda _env: None)
    monkeypatch.setattr(run_mypy, '_resolve_daemon', lambda _daemon, _targets: False)
    monkeypatch.setattr(run_mypy, '_current_mypy_module_path', lambda _python_exe: module_file)

    fingerprint = run_mypy._compute_fingerprint(  # noqa: SLF001
        tmp_path,
        [],
        python_exe=current_python,
        python_version=(3, 12),
        env={},
    )
    _write_cache(tmp_path, {mypy_cache.full_config_cache_key(): {'fingerprint': fingerprint}})
    messages = capture_check_skips(monkeypatch, run_mypy)
    monkeypatch.setattr(
        run_mypy,
        '_run_mypy_batches',
        lambda *args, **kwargs: (_ for _ in ()).throw(  # noqa: ARG005
            AssertionError('_run_mypy_batches should not run on full-config cache hit')
        ),
    )

    code = run_mypy.run(default_args(_MYPY_ARG_DEFAULTS))

    assert code == 0
    assert messages == ['Mypy skipped: cache hit.']


def test_run_saves_full_config_cache_after_success(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    current_python = tmp_path / 'python.exe'
    module_file = tmp_path / 'mypy' / '__init__.py'
    target = 'packages/demo/src/di_effect_demo/api.py'
    target_file = tmp_path / target

    current_python.write_text('', encoding='utf-8')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text('__version__ = "1.0"\n', encoding='utf-8')
    target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text('VALUE: int = 1\n', encoding='utf-8')
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {'tool': {'mypy': {'python_version': '3.12', 'files': ['packages/demo/src']}}},
    )

    monkeypatch.setenv(run_mypy.CACHE_ENV, '1')
    monkeypatch.setattr(run_mypy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_mypy, '_load_target', lambda _root: '3.12')
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy, '_probe_mypy', lambda _python_exe: None)
    monkeypatch.setattr(run_mypy, 'apply_pythonpath', dict)
    monkeypatch.setattr(run_mypy, '_resolve_default_targets', lambda _root: [])
    monkeypatch.setattr(run_mypy, '_resolve_targets', lambda _root, _paths: [])
    monkeypatch.setattr(run_mypy, '_add_warning_filter', lambda _env, _filter_spec: None)
    monkeypatch.setattr(run_mypy, '_ensure_mypy_path', lambda _env: None)
    monkeypatch.setattr(run_mypy, '_resolve_daemon', lambda _daemon, _targets: False)
    monkeypatch.setattr(run_mypy, '_current_mypy_module_path', lambda _python_exe: module_file)
    monkeypatch.setattr(run_mypy, 'emit_check_skip', lambda *args, **kwargs: None)
    monkeypatch.setattr(run_mypy, '_run_mypy_batches', lambda *args, **kwargs: 0)

    code = run_mypy.run(default_args(_MYPY_ARG_DEFAULTS))

    assert code == 0
    assert _read_cache(tmp_path)['entries'][mypy_cache.full_config_cache_key()][
        'fingerprint'
    ] == run_mypy._compute_fingerprint(  # noqa: SLF001
        tmp_path,
        [],
        python_exe=current_python,
        python_version=(3, 12),
        env={},
    )


def test_run_does_not_cache_full_config_without_config_file_targets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    current_python = tmp_path / 'python.exe'
    module_file = tmp_path / 'mypy' / '__init__.py'
    calls = []

    current_python.write_text('', encoding='utf-8')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text('__version__ = "1.0"\n', encoding='utf-8')
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'mypy': {'python_version': '3.12'}}})

    monkeypatch.setenv(run_mypy.CACHE_ENV, '1')
    monkeypatch.setattr(run_mypy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_mypy, '_load_target', lambda _root: '3.12')
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy, '_probe_mypy', lambda _python_exe: None)
    monkeypatch.setattr(run_mypy, 'apply_pythonpath', dict)
    monkeypatch.setattr(run_mypy, '_resolve_default_targets', lambda _root: [])
    monkeypatch.setattr(run_mypy, '_resolve_targets', lambda _root, _paths: [])
    monkeypatch.setattr(run_mypy, '_add_warning_filter', lambda _env, _filter_spec: None)
    monkeypatch.setattr(run_mypy, '_ensure_mypy_path', lambda _env: None)
    monkeypatch.setattr(run_mypy, '_resolve_daemon', lambda _daemon, _targets: False)
    monkeypatch.setattr(run_mypy, '_current_mypy_module_path', lambda _python_exe: module_file)
    monkeypatch.setattr(
        run_mypy,
        '_run_mypy_batches',
        lambda *args, **kwargs: (_ for _ in ()).throw(  # noqa: ARG005
            AssertionError('full-config cache path should not run without config files')
        ),
    )
    monkeypatch.setattr(
        run_mypy,
        '_run_mypy_targets',
        lambda _root, _env, _python_exe, targets, **_kwargs: calls.append(list(targets)) or 0,
    )

    assert run_mypy.run(default_args(_MYPY_ARG_DEFAULTS)) == 0
    assert calls == [[]]
    assert not (tmp_path / run_mypy.DEFAULT_CACHE_PATH).exists()


def test_full_config_fingerprint_tracks_config_file_targets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    current_python = tmp_path / 'python.exe'
    module_file = tmp_path / 'mypy' / '__init__.py'
    target = 'packages/demo/src/di_effect_demo/api.py'
    target_file = tmp_path / target

    current_python.write_text('', encoding='utf-8')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text('__version__ = "1.0"\n', encoding='utf-8')
    target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text('VALUE: int = 1\n', encoding='utf-8')
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {'tool': {'mypy': {'python_version': '3.12', 'files': ['packages/demo/src']}}},
    )
    monkeypatch.setattr(run_mypy, '_current_mypy_module_path', lambda _python_exe: module_file)

    before = run_mypy._compute_fingerprint(  # noqa: SLF001
        tmp_path,
        [],
        python_exe=current_python,
        python_version=(3, 12),
        env={},
    )
    target_file.write_text('VALUE: int = 2\n', encoding='utf-8')
    after = run_mypy._compute_fingerprint(  # noqa: SLF001
        tmp_path,
        [],
        python_exe=current_python,
        python_version=(3, 12),
        env={},
    )

    assert before
    assert after
    assert before != after


def test_run_only_saves_cache_after_success(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    current_python = tmp_path / 'python.exe'
    module_file = tmp_path / 'mypy' / '__init__.py'
    target = 'packages/demo/src/di_effect_demo/api.py'
    target_file = tmp_path / target
    run_codes = iter([1, 0])

    current_python.write_text('', encoding='utf-8')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text('__version__ = "1.0"\n', encoding='utf-8')
    target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text('VALUE: int = 1\n', encoding='utf-8')
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'mypy': {'python_version': '3.12'}}})

    monkeypatch.setenv(run_mypy.CACHE_ENV, '1')
    monkeypatch.setattr(run_mypy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_mypy, '_load_target', lambda _root: '3.12')
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy, '_probe_mypy', lambda _python_exe: None)
    monkeypatch.setattr(run_mypy, 'apply_pythonpath', dict)
    monkeypatch.setattr(run_mypy, '_resolve_default_targets', lambda _root: [target])
    monkeypatch.setattr(run_mypy, '_resolve_targets', lambda _root, _paths: [])
    monkeypatch.setattr(run_mypy, '_add_warning_filter', lambda _env, _filter_spec: None)
    monkeypatch.setattr(run_mypy, '_ensure_mypy_path', lambda _env: None)
    monkeypatch.setattr(run_mypy, '_resolve_daemon', lambda _daemon, _targets: False)
    monkeypatch.setattr(run_mypy, '_current_mypy_module_path', lambda _python_exe: module_file)
    monkeypatch.setattr(run_mypy, 'emit_check_skip', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        run_mypy,
        '_run_mypy_batches',
        lambda *args, **kwargs: next(run_codes),
    )

    first = run_mypy.run(default_args(_MYPY_ARG_DEFAULTS))
    second = run_mypy.run(default_args(_MYPY_ARG_DEFAULTS))

    assert first == 1
    assert second == 0
    assert _read_cache(tmp_path)['entries'][_cache_key(target)]['fingerprint'] == (
        run_mypy._compute_fingerprint(  # noqa: SLF001
            tmp_path,
            [target],
            python_exe=current_python,
            python_version=(3, 12),
            env={},
        )
    )


def test_run_uses_current_python_without_env_discovery(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    current_python = tmp_path / 'python.exe'
    calls = {}

    monkeypatch.delenv(run_mypy.MYPY_ENV_OVERRIDE, raising=False)
    monkeypatch.setattr(run_mypy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_mypy, '_load_target', lambda _root: '3.12')
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(
        run_mypy,
        '_probe_mypy',
        lambda python_exe: calls.setdefault('probes', []).append(python_exe),
    )
    monkeypatch.setattr(
        run_mypy,
        '_iter_candidate_python_paths',
        lambda: (_ for _ in ()).throw(
            AssertionError('_iter_candidate_python_paths should not be called')
        ),
    )
    monkeypatch.setattr(run_mypy, 'apply_pythonpath', dict)
    monkeypatch.setattr(run_mypy, '_resolve_default_targets', lambda _root: ['packages/demo.py'])
    monkeypatch.setattr(run_mypy, '_resolve_targets', lambda _root, _paths: [])
    monkeypatch.setattr(run_mypy, '_add_warning_filter', lambda _env, _filter_spec: None)
    monkeypatch.setattr(run_mypy, '_ensure_mypy_path', lambda _env: None)

    def _fake_run_mypy_targets(
        root: object,
        env: object,
        python_exe: object,
        targets: object,
        *,
        use_daemon: object,
        python_version: object,
    ) -> int:
        calls['run'] = {
            'root': root,
            'env': env,
            'python_exe': python_exe,
            'targets': list(targets),
            'use_daemon': use_daemon,
            'python_version': python_version,
        }
        return 0

    monkeypatch.setattr(run_mypy, '_run_mypy_targets', _fake_run_mypy_targets)

    code = run_mypy.run(default_args(_MYPY_ARG_DEFAULTS))

    assert code == 0
    assert calls['probes'] == [current_python]
    assert calls['run'] == {
        'root': tmp_path,
        'env': {},
        'python_exe': current_python,
        'targets': ['packages/demo.py'],
        'use_daemon': False,
        'python_version': (3, 12),
    }


def test_run_uses_primary_env_roots_when_current_python_lacks_mypy(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    current_python = tmp_path / 'python.exe'
    primary_root = tmp_path / 'var' / 'cache' / 'tox'
    env_python = run_mypy._python_env_executable(primary_root, 'py312')  # noqa: SLF001
    calls = {}

    env_python.parent.mkdir(parents=True, exist_ok=True)
    env_python.write_text('', encoding='utf-8')
    monkeypatch.delenv(run_mypy.MYPY_ENV_OVERRIDE, raising=False)
    monkeypatch.delenv(run_mypy.MYPY_ENV_ROOTS_ENV, raising=False)
    monkeypatch.setattr(run_mypy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_mypy, '_load_target', lambda _root: '3.12')
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy.sys, 'executable', str(current_python))

    def _fake_probe(python_exe: Path) -> None:
        calls.setdefault('probes', []).append(python_exe)
        if python_exe == env_python:
            return
        raise SystemExit(1)

    monkeypatch.setattr(run_mypy, '_probe_mypy', _fake_probe)
    monkeypatch.setattr(run_mypy, '_primary_candidate_env_roots', lambda: (primary_root,))
    monkeypatch.setattr(run_mypy, 'apply_pythonpath', dict)
    monkeypatch.setattr(run_mypy, '_resolve_default_targets', lambda _root: ['packages/demo.py'])
    monkeypatch.setattr(run_mypy, '_resolve_targets', lambda _root, _paths: [])
    monkeypatch.setattr(run_mypy, '_add_warning_filter', lambda _env, _filter_spec: None)
    monkeypatch.setattr(run_mypy, '_ensure_mypy_path', lambda _env: None)

    def _fake_run_mypy_targets(
        root: object,
        env: object,
        python_exe: object,
        targets: object,
        *,
        use_daemon: object,
        python_version: object,
    ) -> int:
        calls['run'] = {
            'root': root,
            'env': env,
            'python_exe': python_exe,
            'targets': list(targets),
            'use_daemon': use_daemon,
            'python_version': python_version,
        }
        return 0

    monkeypatch.setattr(run_mypy, '_run_mypy_targets', _fake_run_mypy_targets)

    code = run_mypy.run(default_args(_MYPY_ARG_DEFAULTS))

    assert code == 0
    assert calls['probes'] == [current_python, env_python]
    assert calls['run'] == {
        'root': tmp_path,
        'env': {},
        'python_exe': env_python,
        'targets': ['packages/demo.py'],
        'use_daemon': False,
        'python_version': (3, 12),
    }


def test_resolve_execution_context_fails_when_no_mypy_candidate(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    current_python = tmp_path / 'python.exe'
    current_python.write_text('', encoding='utf-8')
    messages = []

    monkeypatch.delenv(run_mypy.MYPY_ENV_OVERRIDE, raising=False)
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy, '_iter_candidate_python_paths', lambda: iter([current_python]))

    def _raise_no_mypy(_python_exe: Path) -> None:
        raise SystemExit(1)

    monkeypatch.setattr(run_mypy, '_probe_mypy', _raise_no_mypy)
    monkeypatch.setattr(
        run_mypy,
        'emit_line',
        lambda message, **_kwargs: messages.append(str(message)),
    )

    with pytest.raises(SystemExit) as exc_info:
        run_mypy._resolve_execution_context((3, 12))  # noqa: SLF001

    assert exc_info.value.code == 1
    assert messages == [
        'No compatible python interpreter with mypy found. '
        'Set DI_EFFECT_MYPY_PYTHON to a python with mypy installed.'
    ]


def test_candidate_env_roots_prefers_explicit_override(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    explicit_root = tmp_path / 'shared-envs'
    tox_root = tmp_path / 'var' / 'cache' / 'tox'
    pixi_root = tmp_path / '.pixi' / 'envs'
    explicit_root.mkdir()
    tox_root.mkdir(parents=True)
    pixi_root.mkdir(parents=True)
    monkeypatch.setenv(run_mypy.MYPY_ENV_ROOTS_ENV, str(explicit_root))
    monkeypatch.setattr(run_mypy, 'repo_root', lambda: tmp_path)

    roots = run_mypy._candidate_env_roots()  # noqa: SLF001

    assert roots == (
        explicit_root.resolve(),
        tox_root.resolve(),
        pixi_root.resolve(),
    )


def test_candidate_python_paths_uses_explicit_env_roots_before_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    explicit_root = tmp_path / 'shared-envs'
    current_python = tmp_path / 'current-python'
    tox_root = tmp_path / 'var' / 'cache' / 'tox'
    explicit_root.mkdir()
    tox_root.mkdir(parents=True)
    current_python.write_text('', encoding='utf-8')
    explicit_python = run_mypy._python_env_executable(explicit_root, 'py312')  # noqa: SLF001
    default_python = run_mypy._python_env_executable(tox_root, 'py312')  # noqa: SLF001
    explicit_python.parent.mkdir(parents=True, exist_ok=True)
    default_python.parent.mkdir(parents=True, exist_ok=True)
    explicit_python.write_text('', encoding='utf-8')
    default_python.write_text('', encoding='utf-8')
    monkeypatch.setenv(run_mypy.MYPY_ENV_ROOTS_ENV, str(explicit_root))
    monkeypatch.setattr(run_mypy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_mypy.sys, 'executable', str(current_python))

    candidates = run_mypy._candidate_python_paths()  # noqa: SLF001

    assert candidates[:3] == (
        current_python,
        explicit_python,
        default_python,
    )


def test_candidate_env_roots_resolve_relative_override_from_repo_root(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    relative_root = tmp_path / 'custom-envs'
    tox_root = tmp_path / 'var' / 'cache' / 'tox'
    relative_root.mkdir()
    tox_root.mkdir(parents=True)
    monkeypatch.setenv(run_mypy.MYPY_ENV_ROOTS_ENV, 'custom-envs')
    monkeypatch.setattr(run_mypy, 'repo_root', lambda: tmp_path)

    roots = run_mypy._candidate_env_roots()  # noqa: SLF001

    assert roots[:2] == (
        relative_root.resolve(),
        tox_root.resolve(),
    )


def test_select_python_exe_accepts_path_command(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(run_mypy.MYPY_ENV_OVERRIDE, 'python3.12')
    monkeypatch.setattr(run_mypy, 'find_executable', lambda name: '/opt/py/bin/' + name)

    resolved = run_mypy._select_python_exe()  # noqa: SLF001

    assert resolved == Path('/opt/py/bin/python3.12')


def test_probe_mypy_uses_current_process_module_lookup(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    current_python = tmp_path / 'python.exe'
    current_python.write_text('', encoding='utf-8')
    monkeypatch.setattr(run_mypy.sys, 'executable', str(current_python))
    monkeypatch.setattr(run_mypy, 'run_timed_command', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_mypy, '_current_process_has_module', lambda name: name == 'mypy')
    monkeypatch.setattr(run_mypy, '_current_process_mypy_version', lambda: '2.1.0')
    monkeypatch.setattr(run_mypy, '_load_expected_mypy_version', lambda _root: '2.1.0')

    run_mypy._probe_mypy(current_python)  # noqa: SLF001


def test_load_expected_mypy_version_reads_dev_requirement_pin(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'di_effect': {
                    'dev_requirements': {
                        'markers': {
                            "python_version >= '3.12'": [
                                'ruff==0.15.16',
                                'mypy==2.1.0',
                            ],
                        },
                    },
                },
            },
        },
    )

    assert run_mypy._load_expected_mypy_version(tmp_path) == '2.1.0'  # noqa: SLF001


def test_probe_mypy_warns_on_dev_requirement_version_mismatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    current_python = tmp_path / 'python.exe'
    messages = []

    current_python.write_text('', encoding='utf-8')
    monkeypatch.setattr(run_mypy.sys, 'executable', str(current_python))
    monkeypatch.setattr(run_mypy, '_current_process_has_module', lambda name: name == 'mypy')
    monkeypatch.setattr(run_mypy, '_current_process_mypy_version', lambda: '0.991')
    monkeypatch.setattr(run_mypy, '_load_expected_mypy_version', lambda _root: '2.1.0')
    monkeypatch.setattr(
        run_mypy,
        'emit_line',
        lambda message, **_kwargs: messages.append(str(message)),
    )

    run_mypy._probe_mypy(current_python)  # noqa: SLF001

    assert messages == [
        f'ADVISORY: mypy interpreter {current_python} reports 0.991; '
        'expected version 2.1.0 declared in pyproject.toml. '
        'Install or refresh the dev requirements environment or set DI_EFFECT_MYPY_PYTHON.'
    ]


def test_probe_mypy_accepts_matching_dev_requirement_version(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    current_python = tmp_path / 'python.exe'
    messages = []

    current_python.write_text('', encoding='utf-8')
    monkeypatch.setattr(run_mypy.sys, 'executable', str(current_python))
    monkeypatch.setattr(run_mypy, '_current_process_has_module', lambda name: name == 'mypy')
    monkeypatch.setattr(run_mypy, '_current_process_mypy_version', lambda: '2.1.0')
    monkeypatch.setattr(run_mypy, '_load_expected_mypy_version', lambda _root: '2.1.0')
    monkeypatch.setattr(
        run_mypy,
        'emit_line',
        lambda message, **_kwargs: messages.append(str(message)),
    )

    run_mypy._probe_mypy(current_python)  # noqa: SLF001

    assert messages == []


def test_current_mypy_module_path_probes_selected_interpreter(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    current_python = tmp_path / 'python.exe'
    selected_python = tmp_path / 'py310.exe'
    module_file = tmp_path / 'mypy' / '__init__.py'

    class _Result:
        returncode = 0
        stdout = str(module_file)
        stderr = ''

    current_python.write_text('', encoding='utf-8')
    selected_python.write_text('', encoding='utf-8')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text('__version__ = "1.0"\n', encoding='utf-8')
    monkeypatch.setattr(run_mypy.sys, 'executable', str(current_python))
    monkeypatch.setattr(run_mypy, 'run_timed_command', lambda *_args, **_kwargs: _Result())

    assert run_mypy._current_mypy_module_path(selected_python) == module_file  # noqa: SLF001


def test_probe_dmypy_uses_current_process_module_lookup(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    current_python = tmp_path / 'python.exe'
    current_python.write_text('', encoding='utf-8')
    monkeypatch.setattr(run_mypy.sys, 'executable', str(current_python))
    monkeypatch.setattr(run_mypy, 'run_timed_command', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_mypy, '_current_process_has_module', lambda name: name == 'mypy.dmypy')

    assert run_mypy._probe_dmypy(current_python) is True  # noqa: SLF001
