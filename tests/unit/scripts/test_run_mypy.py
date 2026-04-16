"""Tests for scripts.run.run_mypy."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_stdlib.config.loaders.files import write_toml_mapping
from scripts.run import run_mypy


def _passthrough_prepare_cli_args(_ctx, **kwargs):
    payload = {
        key: value
        for key, value in kwargs.items()
        if key not in {'config_path', 'config_section', 'log_json', 'script_path'}
    }
    return SimpleNamespace(**payload)


# ============================================================================
# Tests
# ============================================================================


def test_typed_ast_fallback_target_upgrades_legacy_versions():
    assert run_mypy._typed_ast_fallback_target((3, 6)) == (3, 8)  # noqa: SLF001
    assert run_mypy._typed_ast_fallback_target((3, 7)) == (3, 8)  # noqa: SLF001
    assert run_mypy._typed_ast_fallback_target((3, 8)) == (3, 8)  # noqa: SLF001


def test_run_mypy_includes_python_version_flag(monkeypatch, tmp_path: Path):
    captured = {}

    def _fake_run(command, cwd=None, env=None):  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        captured['env'] = dict(env or {})

        class _Result:
            returncode = 0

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
        '--python-version',
        '3.8',
        'packages/demo.py',
    ]


def test_run_mypy_skips_follow_imports_for_non_package_targets(monkeypatch, tmp_path: Path):
    captured = {}

    def _fake_run(command, cwd=None, env=None):  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        captured['env'] = dict(env or {})

        class _Result:
            returncode = 0

        return _Result()

    monkeypatch.setattr(run_mypy, 'run_command', _fake_run)
    code = run_mypy._run_mypy(  # noqa: SLF001
        tmp_path,
        {'PYTHONPATH': '/workspace'},
        Path('/usr/local/bin/python'),
        ['scripts/checks/check_cli_completions.py'],
        use_daemon=False,
        python_version=(3, 8),
    )
    assert code == 0
    assert captured['command'] == [
        '/usr/local/bin/python',
        '-m',
        'mypy',
        '--python-version',
        '3.8',
        '--follow-imports',
        'skip',
        'scripts/checks/check_cli_completions.py',
    ]


def test_resolve_default_targets_uses_changed_repo_python_files(monkeypatch, tmp_path: Path):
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
        run_mypy,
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


def test_run_mypy_targets_batches_changed_files_by_package(monkeypatch, tmp_path: Path):
    calls = []

    def _fake_run(
        _root,
        _env,
        _python_exe,
        targets,
        *,
        use_daemon,
        python_version,  # noqa: ANN001
    ):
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


def test_run_skips_on_cache_hit(monkeypatch, tmp_path: Path):
    current_python = tmp_path / 'python.exe'
    module_file = tmp_path / 'mypy' / '__init__.py'
    target = 'packages/demo/src/di_effect_demo/api.py'
    target_file = tmp_path / target
    messages = []

    current_python.write_text('', encoding='utf-8')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text('__version__ = "1.0"\n', encoding='utf-8')
    target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text('VALUE: int = 1\n', encoding='utf-8')
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'mypy': {'python_version': '3.12'}}})

    monkeypatch.setenv(run_mypy.CACHE_ENV, '1')
    monkeypatch.setattr(run_mypy, 'prepare_cli_args', _passthrough_prepare_cli_args)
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
    monkeypatch.setattr(
        run_mypy,
        'load_cache_entries',
        lambda *args, **kwargs: {run_mypy._cache_key([target]): {'fingerprint': fingerprint}},  # noqa: SLF001
    )
    monkeypatch.setattr(
        run_mypy,
        'emit_check_skip',
        lambda label, *, reason: messages.append('{0} skipped: {1}.'.format(label, reason)),
    )
    monkeypatch.setattr(
        run_mypy,
        '_run_mypy_batches',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('_run_mypy_batches should not run on cache hit')
        ),
    )

    code = run_mypy.run(
        ctx=None,
        paths=None,
        daemon=False,
        config_path='tooling.toml',
        config_section='scripts.run.run_mypy',
        log_json=False,
    )

    assert code == 0
    assert messages == ['Mypy skipped: cache hit.']


def test_run_skips_on_cache_hit_with_typed_ast_fallback(monkeypatch, tmp_path: Path):
    current_python = tmp_path / 'python.exe'
    module_file = tmp_path / 'mypy' / '__init__.py'
    target = 'packages/demo/src/di_effect_demo/api.py'
    target_file = tmp_path / target
    messages = []

    current_python.write_text('', encoding='utf-8')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text('__version__ = "1.0"\\n', encoding='utf-8')
    target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text('VALUE: int = 1\\n', encoding='utf-8')
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'mypy': {'python_version': '3.6'}}})

    monkeypatch.setenv(run_mypy.CACHE_ENV, '1')
    monkeypatch.setenv(run_mypy.MYPY_TYPED_AST_FALLBACK_ENV, '1')
    monkeypatch.setattr(run_mypy, 'prepare_cli_args', _passthrough_prepare_cli_args)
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
    monkeypatch.setattr(
        run_mypy,
        'load_cache_entries',
        lambda *args, **kwargs: {run_mypy._cache_key([target]): {'fingerprint': fingerprint}},  # noqa: SLF001
    )
    monkeypatch.setattr(
        run_mypy,
        'emit_check_skip',
        lambda label, *, reason: messages.append('{0} skipped: {1}.'.format(label, reason)),
    )
    monkeypatch.setattr(
        run_mypy,
        '_run_mypy_batches',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('_run_mypy_batches should not run on cache hit')
        ),
    )

    code = run_mypy.run(
        ctx=None,
        paths=None,
        daemon=False,
        config_path='tooling.toml',
        config_section='scripts.run.run_mypy',
        log_json=False,
    )

    assert code == 0
    assert messages == ['Mypy skipped: cache hit.']


def test_run_only_saves_cache_after_success(monkeypatch, tmp_path: Path):
    current_python = tmp_path / 'python.exe'
    module_file = tmp_path / 'mypy' / '__init__.py'
    target = 'packages/demo/src/di_effect_demo/api.py'
    target_file = tmp_path / target
    saved = []
    run_codes = iter([1, 0])

    current_python.write_text('', encoding='utf-8')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text('__version__ = "1.0"\n', encoding='utf-8')
    target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text('VALUE: int = 1\n', encoding='utf-8')
    write_toml_mapping(tmp_path / 'pyproject.toml', {'tool': {'mypy': {'python_version': '3.12'}}})

    monkeypatch.setenv(run_mypy.CACHE_ENV, '1')
    monkeypatch.setattr(run_mypy, 'prepare_cli_args', _passthrough_prepare_cli_args)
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
    monkeypatch.setattr(run_mypy, 'load_cache_entries', lambda *args, **kwargs: {})
    monkeypatch.setattr(run_mypy, 'save_cache_entries', lambda **kwargs: saved.append(kwargs))
    monkeypatch.setattr(run_mypy, 'emit_check_skip', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        run_mypy,
        '_run_mypy_batches',
        lambda *args, **kwargs: next(run_codes),
    )

    first = run_mypy.run(
        ctx=None,
        paths=None,
        daemon=False,
        config_path='tooling.toml',
        config_section='scripts.run.run_mypy',
        log_json=False,
    )
    second = run_mypy.run(
        ctx=None,
        paths=None,
        daemon=False,
        config_path='tooling.toml',
        config_section='scripts.run.run_mypy',
        log_json=False,
    )

    assert first == 1
    assert second == 0
    assert len(saved) == 1
    assert saved[0]['entries'][run_mypy._cache_key([target])] == {
        'fingerprint': run_mypy._compute_fingerprint(  # noqa: SLF001
            tmp_path,
            [target],
            python_exe=current_python,
            python_version=(3, 12),
            env={},
        )
    }


def test_run_uses_current_python_without_env_discovery(monkeypatch, tmp_path: Path):
    current_python = tmp_path / 'python.exe'
    calls = {}

    monkeypatch.delenv(run_mypy.MYPY_ENV_OVERRIDE, raising=False)
    monkeypatch.setattr(run_mypy, 'prepare_cli_args', _passthrough_prepare_cli_args)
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
        root,
        env,
        python_exe,
        targets,
        *,
        use_daemon,
        python_version,
    ):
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

    code = run_mypy.run(
        ctx=None,
        paths=None,
        daemon=False,
        config_path='tooling.toml',
        config_section='scripts.run.run_mypy',
        log_json=False,
    )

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


def test_run_avoids_cmd_env_discovery_when_primary_roots_find_typed_ast(
    monkeypatch,
    tmp_path: Path,
):
    current_python = tmp_path / 'python.exe'
    home = tmp_path / 'home'
    primary_root = home / run_mypy.MYPY_ENV_ROOT
    typed_ast_python = run_mypy._python_env_executable(primary_root, 'py310')  # noqa: SLF001
    calls = {}

    home.mkdir()
    typed_ast_python.parent.mkdir(parents=True, exist_ok=True)
    typed_ast_python.write_text('', encoding='utf-8')
    monkeypatch.delenv(run_mypy.MYPY_ENV_OVERRIDE, raising=False)
    monkeypatch.delenv(run_mypy.MYPY_CONDA_ENVS_ENV, raising=False)
    monkeypatch.setattr(run_mypy, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(run_mypy, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_mypy, '_load_target', lambda _root: '3.7')
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy.sys, 'executable', str(current_python))

    def _fake_probe(python_exe: Path) -> None:
        calls.setdefault('probes', []).append(python_exe)
        if python_exe in {current_python, typed_ast_python}:
            return
        raise SystemExit(1)

    def _fail_cmd_env_roots():
        raise AssertionError('_candidate_env_roots_from_cmd should not be called')

    monkeypatch.setattr(run_mypy, '_probe_mypy', _fake_probe)
    monkeypatch.setattr(
        run_mypy,
        '_has_typed_ast',
        lambda python_exe: python_exe == typed_ast_python,
    )
    monkeypatch.setattr(run_mypy, '_primary_candidate_env_roots', lambda: (primary_root,))
    monkeypatch.setattr(run_mypy, '_candidate_env_roots_from_cmd', _fail_cmd_env_roots)
    monkeypatch.setattr(run_mypy, 'apply_pythonpath', dict)
    monkeypatch.setattr(run_mypy, '_resolve_default_targets', lambda _root: ['packages/demo.py'])
    monkeypatch.setattr(run_mypy, '_resolve_targets', lambda _root, _paths: [])
    monkeypatch.setattr(run_mypy, '_add_warning_filter', lambda _env, _filter_spec: None)
    monkeypatch.setattr(run_mypy, '_ensure_mypy_path', lambda _env: None)

    def _fake_run_mypy_targets(
        root,
        env,
        python_exe,
        targets,
        *,
        use_daemon,
        python_version,
    ):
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

    code = run_mypy.run(
        ctx=None,
        paths=None,
        daemon=False,
        config_path='tooling.toml',
        config_section='scripts.run.run_mypy',
        log_json=False,
    )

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


def test_candidate_env_roots_prefers_explicit_override(tmp_path: Path, monkeypatch):
    home = tmp_path / 'home'
    explicit_root = tmp_path / 'shared-envs'
    home.mkdir()
    explicit_root.mkdir()
    monkeypatch.delenv('CONDA_EXE', raising=False)
    monkeypatch.delenv('MAMBA_EXE', raising=False)
    monkeypatch.delenv('MICROMAMBA_EXE', raising=False)
    monkeypatch.delenv('CONDA_PREFIX', raising=False)
    monkeypatch.delenv('MAMBA_ROOT_PREFIX', raising=False)
    monkeypatch.delenv('PROGRAMDATA', raising=False)
    monkeypatch.delenv('SYSTEMDRIVE', raising=False)
    monkeypatch.setenv(run_mypy.MYPY_CONDA_ENVS_ENV, str(explicit_root))
    monkeypatch.setattr(run_mypy.Path, 'home', lambda: home)
    monkeypatch.setattr(run_mypy, 'find_executable', lambda *_args, **_kwargs: None)

    roots = run_mypy._candidate_env_roots()  # noqa: SLF001

    assert roots == (
        explicit_root.resolve(),
        home / run_mypy.MYPY_ENV_ROOT,
        home / 'miniconda3' / 'envs',
        home / 'anaconda3' / 'envs',
        home / 'miniforge3' / 'envs',
        home / 'mambaforge' / 'envs',
    )


def test_candidate_python_paths_uses_explicit_env_roots_before_default(tmp_path: Path, monkeypatch):
    home = tmp_path / 'home'
    explicit_root = tmp_path / 'shared-envs'
    current_python = tmp_path / 'current-python'
    home.mkdir()
    explicit_root.mkdir()
    monkeypatch.delenv('CONDA_EXE', raising=False)
    monkeypatch.delenv('MAMBA_EXE', raising=False)
    monkeypatch.delenv('MICROMAMBA_EXE', raising=False)
    monkeypatch.delenv('CONDA_PREFIX', raising=False)
    monkeypatch.delenv('MAMBA_ROOT_PREFIX', raising=False)
    current_python.write_text('', encoding='utf-8')
    explicit_python = run_mypy._python_env_executable(explicit_root, 'py312')  # noqa: SLF001
    default_python = run_mypy._python_env_executable(  # noqa: SLF001
        home / run_mypy.MYPY_ENV_ROOT,
        'py311',
    )
    explicit_python.parent.mkdir(parents=True, exist_ok=True)
    default_python.parent.mkdir(parents=True, exist_ok=True)
    explicit_python.write_text('', encoding='utf-8')
    default_python.write_text('', encoding='utf-8')
    monkeypatch.setenv(run_mypy.MYPY_CONDA_ENVS_ENV, str(explicit_root))
    monkeypatch.setattr(run_mypy.Path, 'home', lambda: home)
    monkeypatch.setattr(run_mypy.sys, 'executable', str(current_python))
    monkeypatch.setattr(run_mypy, 'find_executable', lambda *_args, **_kwargs: None)

    candidates = run_mypy._candidate_python_paths()  # noqa: SLF001

    assert candidates[:3] == (
        current_python,
        explicit_python,
        default_python,
    )


def test_candidate_env_roots_include_active_conda_base(monkeypatch, tmp_path: Path):
    home = tmp_path / 'home'
    conda_root = tmp_path / 'miniforge3'
    conda_exe = conda_root / 'condabin' / 'conda'
    home.mkdir()
    conda_exe.parent.mkdir(parents=True, exist_ok=True)
    conda_exe.write_text('', encoding='utf-8')
    monkeypatch.delenv(run_mypy.MYPY_CONDA_ENVS_ENV, raising=False)
    monkeypatch.setenv('CONDA_EXE', str(conda_exe))
    monkeypatch.delenv('MAMBA_EXE', raising=False)
    monkeypatch.delenv('MICROMAMBA_EXE', raising=False)
    monkeypatch.delenv('CONDA_PREFIX', raising=False)
    monkeypatch.delenv('MAMBA_ROOT_PREFIX', raising=False)
    monkeypatch.setattr(run_mypy.Path, 'home', lambda: home)
    monkeypatch.setattr(run_mypy, 'find_executable', lambda *_args, **_kwargs: None)

    roots = run_mypy._candidate_env_roots()  # noqa: SLF001

    assert conda_root.resolve() / 'envs' in roots


def test_candidate_env_roots_include_windows_system_conda_locations(monkeypatch, tmp_path: Path):
    home = tmp_path / 'home'
    home.mkdir()
    monkeypatch.delenv(run_mypy.MYPY_CONDA_ENVS_ENV, raising=False)
    monkeypatch.delenv('CONDA_EXE', raising=False)
    monkeypatch.delenv('MAMBA_EXE', raising=False)
    monkeypatch.delenv('MICROMAMBA_EXE', raising=False)
    monkeypatch.delenv('CONDA_PREFIX', raising=False)
    monkeypatch.delenv('MAMBA_ROOT_PREFIX', raising=False)
    monkeypatch.setenv('PROGRAMDATA', 'E:/ProgramData')
    monkeypatch.setenv('SYSTEMDRIVE', 'F:')
    monkeypatch.setattr(run_mypy.Path, 'home', lambda: home)
    monkeypatch.setattr(run_mypy.os, 'name', 'nt', raising=False)
    monkeypatch.setattr(run_mypy, 'find_executable', lambda *_args, **_kwargs: None)

    roots = run_mypy._candidate_env_roots()  # noqa: SLF001

    rendered_roots = {str(path) for path in roots}

    assert 'E:/ProgramData/Miniconda3/envs' in rendered_roots
    assert 'E:/ProgramData/Miniforge3/envs' in rendered_roots
    assert 'F:/Anaconda3/envs' in rendered_roots
    assert 'F:/Mambaforge/envs' in rendered_roots


def test_select_python_exe_accepts_path_command(monkeypatch):
    monkeypatch.setenv(run_mypy.MYPY_ENV_OVERRIDE, 'python3.12')
    monkeypatch.setattr(run_mypy, 'find_executable', lambda name: '/opt/py/bin/' + name)

    resolved = run_mypy._select_python_exe()  # noqa: SLF001

    assert resolved == Path('/opt/py/bin/python3.12')


def test_probe_mypy_uses_current_process_module_lookup(monkeypatch, tmp_path: Path):
    current_python = tmp_path / 'python.exe'
    current_python.write_text('', encoding='utf-8')
    monkeypatch.setattr(run_mypy.sys, 'executable', str(current_python))
    monkeypatch.setattr(run_mypy, 'run_timed_command', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_mypy, '_current_process_has_module', lambda name: name == 'mypy')

    run_mypy._probe_mypy(current_python)  # noqa: SLF001


def test_has_typed_ast_uses_current_process_module_lookup(monkeypatch, tmp_path: Path):
    current_python = tmp_path / 'python.exe'
    current_python.write_text('', encoding='utf-8')
    monkeypatch.setattr(run_mypy.sys, 'executable', str(current_python))
    monkeypatch.setattr(run_mypy, 'run_timed_command', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_mypy, '_current_process_has_module', lambda name: name == 'typed_ast')

    assert run_mypy._has_typed_ast(current_python) is True  # noqa: SLF001


def test_current_mypy_module_path_probes_selected_interpreter(monkeypatch, tmp_path: Path):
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


def test_probe_dmypy_uses_current_process_module_lookup(monkeypatch, tmp_path: Path):
    current_python = tmp_path / 'python.exe'
    current_python.write_text('', encoding='utf-8')
    monkeypatch.setattr(run_mypy.sys, 'executable', str(current_python))
    monkeypatch.setattr(run_mypy, 'run_timed_command', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(run_mypy, '_current_process_has_module', lambda name: name == 'mypy.dmypy')

    assert run_mypy._probe_dmypy(current_python) is True  # noqa: SLF001
