"""Tests for scripts.run.run_mypy."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.run import run_mypy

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


def test_resolve_default_targets_uses_changed_package_python_files(monkeypatch, tmp_path: Path):
    package_file = tmp_path / 'packages' / 'demo' / 'src' / 'di_effect_demo' / 'api.py'
    package_file.parent.mkdir(parents=True, exist_ok=True)
    package_file.write_text('VALUE = 1\n', encoding='utf-8')
    monkeypatch.setattr(
        run_mypy,
        'git_changed_files',
        lambda _root, base, head: ['packages/demo/src/di_effect_demo/api.py', 'docs/guide.md'],
    )

    targets = run_mypy._resolve_default_targets(tmp_path)  # noqa: SLF001

    assert targets == ['packages/demo/src/di_effect_demo/api.py']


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
    expected_program_data_miniconda = Path('E:/ProgramData/Miniconda3/envs')
    expected_program_data_miniforge = Path('E:/ProgramData/Miniforge3/envs')
    expected_system_drive_anaconda = Path('F:/Anaconda3/envs')
    expected_system_drive_mambaforge = Path('F:/Mambaforge/envs')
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

    assert expected_program_data_miniconda in roots
    assert expected_program_data_miniforge in roots
    assert expected_system_drive_anaconda in roots
    assert expected_system_drive_mambaforge in roots


def test_select_python_exe_accepts_path_command(monkeypatch):
    monkeypatch.setenv(run_mypy.MYPY_ENV_OVERRIDE, 'python3.12')
    monkeypatch.setattr(run_mypy, 'find_executable', lambda name: '/opt/py/bin/' + name)

    resolved = run_mypy._select_python_exe()  # noqa: SLF001

    assert resolved == Path('/opt/py/bin/python3.12')
