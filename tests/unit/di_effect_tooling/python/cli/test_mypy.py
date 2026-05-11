"""Tests for the package-owned mypy runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.python.cli.mypy.control as run_mypy
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.workflow.caching.scoped_batch_cache import compute_target_cache_key
from tests._factories import default_args
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file
from tests.unit.di_effect_tooling.support.reporting import capture_check_skips

# ============================================================================
# Test Data
# ============================================================================

_MYPY_ARG_DEFAULTS = {'paths': None, 'daemon': False}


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


def test_typed_ast_fallback_target_upgrades_retired_versions() -> None:
    assert run_mypy._typed_ast_fallback_target((3, 6)) == (3, 8)  # noqa: SLF001
    assert run_mypy._typed_ast_fallback_target((3, 7)) == (3, 8)  # noqa: SLF001
    assert run_mypy._typed_ast_fallback_target((3, 8)) == (3, 8)  # noqa: SLF001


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


def test_resolve_default_targets_uses_changed_package_python_files(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    package_file = tmp_path / 'packages' / 'demo' / 'src' / 'di_effect_demo' / 'api.py'
    script_file = tmp_path / 'scripts' / 'checks' / 'demo.py'
    test_file = tmp_path / 'tests' / 'unit' / 'test_demo.py'
    package_file.parent.mkdir(parents=True, exist_ok=True)
    script_file.parent.mkdir(parents=True, exist_ok=True)
    test_file.parent.mkdir(parents=True, exist_ok=True)
    package_file.write_text('VALUE = 1\n', encoding='utf-8')
    script_file.write_text('VALUE = 1\n', encoding='utf-8')
    test_file.write_text('VALUE = 1\n', encoding='utf-8')
    monkeypatch.setattr(
        run_mypy.python_targets,
        'git_changed_files',
        lambda _root, base, head: [
            'packages/demo/src/di_effect_demo/api.py',
            'scripts/checks/demo.py',
            'tests/unit/test_demo.py',
            'docs/guide.md',
        ],
    )

    targets = run_mypy._resolve_default_targets(tmp_path)  # noqa: SLF001

    assert targets == [
        'packages/demo/src/di_effect_demo/api.py',
        'scripts/checks/demo.py',
        'tests/unit/test_demo.py',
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
    monkeypatch.setattr(run_mypy, '_has_typed_ast', lambda _python_exe: True)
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


def test_run_skips_on_cache_hit_with_typed_ast_fallback(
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
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'mypy': {'python_version': '3.6'}}})

    monkeypatch.setenv(run_mypy.CACHE_ENV, '1')
    monkeypatch.setenv(run_mypy.MYPY_TYPED_AST_FALLBACK_ENV, '1')
    monkeypatch.setattr(run_mypy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_mypy, '_load_target', lambda _root: '3.6')
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy, '_iter_candidate_python_paths', lambda: iter([current_python]))
    monkeypatch.setattr(run_mypy, '_probe_mypy', lambda _python_exe: None)
    monkeypatch.setattr(run_mypy, '_has_typed_ast', lambda _python_exe: False)
    monkeypatch.setattr(run_mypy, '_emit_typed_ast_fallback', lambda *_args, **_kwargs: None)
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
        python_version=(3, 8),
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
    monkeypatch.setattr(run_mypy, '_has_typed_ast', lambda _python_exe: True)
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
    monkeypatch.setattr(run_mypy, '_has_typed_ast', lambda _python_exe: True)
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


def test_run_uses_primary_env_roots_when_they_find_typed_ast(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    current_python = tmp_path / 'python.exe'
    primary_root = tmp_path / 'var' / 'cache' / 'tox'
    typed_ast_python = run_mypy._python_env_executable(primary_root, 'py310')  # noqa: SLF001
    calls = {}

    typed_ast_python.parent.mkdir(parents=True, exist_ok=True)
    typed_ast_python.write_text('', encoding='utf-8')
    monkeypatch.delenv(run_mypy.MYPY_ENV_OVERRIDE, raising=False)
    monkeypatch.delenv(run_mypy.MYPY_ENV_ROOTS_ENV, raising=False)
    monkeypatch.setattr(run_mypy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_mypy, '_load_target', lambda _root: '3.7')
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy.sys, 'executable', str(current_python))

    def _fake_probe(python_exe: Path) -> None:
        calls.setdefault('probes', []).append(python_exe)
        if python_exe in {current_python, typed_ast_python}:
            return
        raise SystemExit(1)

    monkeypatch.setattr(run_mypy, '_probe_mypy', _fake_probe)
    monkeypatch.setattr(
        run_mypy,
        '_has_typed_ast',
        lambda python_exe: python_exe == typed_ast_python,
    )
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
    assert calls['probes'] == [current_python, typed_ast_python]
    assert calls['run'] == {
        'root': tmp_path,
        'env': {},
        'python_exe': typed_ast_python,
        'targets': ['packages/demo.py'],
        'use_daemon': False,
        'python_version': (3, 7),
    }


def test_typed_ast_fallback_can_fail_hard_for_retired_targets(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    current_python = tmp_path / 'python.exe'
    current_python.write_text('', encoding='utf-8')
    messages = []

    monkeypatch.setenv(run_mypy.MYPY_ENV_OVERRIDE, str(current_python))
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy, '_probe_mypy', lambda _python_exe: None)
    monkeypatch.setattr(run_mypy, '_has_typed_ast', lambda _python_exe: False)
    monkeypatch.setattr(
        run_mypy,
        'emit_line',
        lambda message, **_kwargs: messages.append(str(message)),
    )

    with pytest.raises(SystemExit) as exc_info:
        run_mypy._resolve_execution_context(  # noqa: SLF001
            (3, 7),
            allow_typed_ast_fallback=False,
        )

    assert exc_info.value.code == 1
    assert messages == [
        'typed_ast is required for python_version 3.7. '
        'Install typed-ast or set DI_EFFECT_MYPY_PYTHON to a python with typed-ast installed.'
    ]


def test_typed_ast_fallback_notice_is_opt_in(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    current_python = tmp_path / 'python.exe'
    current_python.write_text('', encoding='utf-8')
    messages = []

    monkeypatch.setenv(run_mypy.MYPY_ENV_OVERRIDE, str(current_python))
    monkeypatch.delenv(run_mypy.MYPY_TYPED_AST_FALLBACK_NOTICE_ENV, raising=False)
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy, '_probe_mypy', lambda _python_exe: None)
    monkeypatch.setattr(run_mypy, '_has_typed_ast', lambda _python_exe: False)
    monkeypatch.setattr(
        run_mypy,
        'emit_line',
        lambda message, **_kwargs: messages.append(str(message)),
    )

    effective, python_exe = run_mypy._resolve_execution_context(  # noqa: SLF001
        (3, 7),
        allow_typed_ast_fallback=True,
    )

    assert (effective, python_exe) == ((3, 8), current_python)
    assert messages == []

    monkeypatch.setenv(run_mypy.MYPY_TYPED_AST_FALLBACK_NOTICE_ENV, '1')
    run_mypy._resolve_execution_context(  # noqa: SLF001
        (3, 7),
        allow_typed_ast_fallback=True,
    )

    assert messages == [
        f'typed_ast unavailable for {current_python}; fallback mypy target 3.8 '
        '(requested 3.7). Set DI_EFFECT_MYPY_ALLOW_TYPED_AST_FALLBACK=0 to fail hard.'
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
    default_python = run_mypy._python_env_executable(tox_root, 'py311')  # noqa: SLF001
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

    run_mypy._probe_mypy(current_python)  # noqa: SLF001


def test_has_typed_ast_uses_current_process_module_lookup(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    current_python = tmp_path / 'python.exe'
    current_python.write_text('', encoding='utf-8')
    monkeypatch.setattr(run_mypy.sys, 'executable', str(current_python))
    monkeypatch.setattr(run_mypy, 'run_timed_command', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_mypy, '_current_process_has_module', lambda name: name == 'typed_ast')

    assert run_mypy._has_typed_ast(current_python) is True  # noqa: SLF001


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
