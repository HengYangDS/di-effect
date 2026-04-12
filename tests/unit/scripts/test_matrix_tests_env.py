"""Tests for scripts.run.matrix_tests_env."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.config.loaders.files import write_toml_mapping
from scripts.run import matrix_tests_env as module

# ============================================================================
# Tests
# ============================================================================


def test_explicit_conda_env_dirs_from_env_parses_pathsep_and_dedupes(
    tmp_path: Path,
    monkeypatch,
):
    env_a = tmp_path / 'conda-a'
    env_b = tmp_path / 'conda-b'
    env_a.mkdir()
    env_b.mkdir()
    raw = module.os.pathsep.join(
        [
            str(env_a),
            ' {0} '.format(env_b),
            str(env_a),
            str(tmp_path / 'missing'),
        ]
    )
    monkeypatch.setenv(module._MATRIX_CONDA_ENVS_ENV, raw)

    resolved = module._explicit_conda_env_dirs_from_env()  # noqa: SLF001

    assert resolved == [env_a.resolve(), env_b.resolve()]


def test_build_windows_candidates_prepends_explicit_env_dirs(tmp_path: Path, monkeypatch):
    home = tmp_path / 'home'
    explicit_envs = tmp_path / 'shared-envs'
    home.mkdir()
    explicit_envs.mkdir()
    monkeypatch.setenv(module._MATRIX_CONDA_ENVS_ENV, str(explicit_envs))
    monkeypatch.setattr(module.Path, 'home', lambda: home)
    monkeypatch.setattr(module, '_get_conda_roots', lambda: ())
    monkeypatch.setattr(module, 'get_env_bool', lambda *_args, **_kwargs: False)

    candidates = module._build_windows_candidates()  # noqa: SLF001

    assert candidates[:2] == [
        str(explicit_envs.resolve()),
        str(home / '.conda' / 'envs'),
    ]


def test_build_posix_candidates_prepends_explicit_env_dirs(tmp_path: Path, monkeypatch):
    home = tmp_path / 'home'
    explicit_envs = tmp_path / 'shared-envs'
    home.mkdir()
    explicit_envs.mkdir()
    monkeypatch.setenv(module._MATRIX_CONDA_ENVS_ENV, str(explicit_envs))
    monkeypatch.setattr(module.Path, 'home', lambda: home)
    monkeypatch.setattr(module, '_get_conda_roots', lambda: ())

    candidates = module._build_posix_candidates()  # noqa: SLF001

    assert candidates == [
        str(explicit_envs.resolve()),
        str(home / '.conda' / 'envs'),
        str(home / 'miniconda3' / 'envs'),
        str(home / 'anaconda3' / 'envs'),
        str(home / 'miniforge3' / 'envs'),
        str(home / 'mambaforge' / 'envs'),
    ]


def test_conda_root_from_exe_accepts_micromamba(tmp_path: Path):
    root = tmp_path / 'micromamba-root'
    exe = root / 'bin' / 'micromamba'
    exe.parent.mkdir(parents=True, exist_ok=True)
    exe.write_text('', encoding='utf-8')

    resolved = module._conda_root_from_exe(exe)  # noqa: SLF001

    assert resolved == root.resolve()


def test_build_windows_system_conda_env_dirs_uses_env_anchors(monkeypatch):
    monkeypatch.setenv('ProgramData', 'E:/ProgramData')
    monkeypatch.setenv('SystemDrive', 'F:')

    candidates = module._build_windows_system_conda_env_dirs()  # noqa: SLF001

    assert Path('E:/ProgramData/Miniconda3/envs') in candidates
    assert Path('E:/ProgramData/Miniforge3/envs') in candidates
    assert Path('F:/Anaconda3/envs') in candidates
    assert Path('F:/Mambaforge/envs') in candidates


def test_load_policy_range_reads_shared_python_policy(tmp_path: Path):
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {'tool': {'di_effect': {'python': {'min': '3.10', 'max': '3.13'}}}},
    )

    assert module._load_policy_range(tmp_path) == ((3, 10), (3, 13))  # noqa: SLF001


def test_load_policy_range_returns_none_for_invalid_policy(tmp_path: Path):
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {'tool': {'di_effect': {'python': {'min': 'stable', 'max': '3.13'}}}},
    )

    assert module._load_policy_range(tmp_path) is None  # noqa: SLF001


def test_build_env_for_python_sets_conda_prefix_for_posix_env(tmp_path: Path):
    env_root = tmp_path / 'miniforge3' / 'envs' / 'py312'
    python_exe = env_root / 'bin' / 'python'
    python_exe.parent.mkdir(parents=True, exist_ok=True)
    python_exe.write_text('', encoding='utf-8')
    (env_root / 'conda-meta').mkdir(parents=True, exist_ok=True)

    env = module._build_env_for_python(  # noqa: SLF001
        str(python_exe),
        {'PATH': '/usr/bin', 'CONDA_PREFIX': 'stale', 'CONDA_DEFAULT_ENV': 'stale'},
    )

    assert env['CONDA_PREFIX'] == str(env_root.resolve())
    assert env['CONDA_DEFAULT_ENV'] == 'py312'
    assert env['PATH'].split(module.os.pathsep)[0] == str(python_exe.parent.resolve())


def test_resolve_python_explicit_command_uses_path_lookup(monkeypatch):
    monkeypatch.setattr(module, 'find_executable', lambda name: '/opt/py/bin/' + name)

    resolved = module._resolve_python('python3.12', [])  # noqa: SLF001

    assert resolved == '/opt/py/bin/python3.12'
