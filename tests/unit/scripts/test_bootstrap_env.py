"""Tests for scripts.env.bootstrap_env."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.env import bootstrap_env

# ============================================================================
# Tests
# ============================================================================


def test_host_section_surfaces_canonical_workspace_bootstrap(monkeypatch, tmp_path: Path):
    contract = SimpleNamespace(env_name='di-effect', python_version='3.12')
    monkeypatch.setattr(bootstrap_env, 'load_host_env_contract', lambda root: contract)

    title, lines = bootstrap_env._host_section(tmp_path)  # noqa: SLF001

    assert title == 'canonical host env'
    assert lines[0] == '# canonical baseline: di-effect (Python 3.12)'
    assert lines[1] == 'python -m scripts.ops.bootstrap_local_workspace apply'


def test_pip_section_targets_created_venv_python(tmp_path: Path):
    _title, lines = bootstrap_env._pip_section(tmp_path, None)  # noqa: SLF001

    assert lines[0] == str(
        'python -m venv {0}'.format((tmp_path / 'var' / 'venvs' / 'dev').as_posix())
    )
    assert '--python' in lines[3]
    assert (tmp_path / 'var' / 'venvs' / 'dev').as_posix() in lines[3]


def test_uv_section_targets_created_venv_python(tmp_path: Path):
    _title, lines = bootstrap_env._uv_section(  # noqa: SLF001
        tmp_path,
        None,
        python='3.12',
        default_python='3.12',
    )

    assert lines[0] == str(
        'uv venv {0} --python 3.12'.format((tmp_path / 'var' / 'venvs' / 'dev').as_posix())
    )
    assert '--python' in lines[1]
    assert (tmp_path / 'var' / 'venvs' / 'dev').as_posix() in lines[1]


def test_run_rejects_apply_for_legacy_compat_sections(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(bootstrap_env, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(bootstrap_env, 'get_python_default', lambda root: '3.12')
    monkeypatch.setattr(
        bootstrap_env,
        '_sections',
        lambda *args, **kwargs: [
            (
                'host',
                'canonical host env',
                ['python -m scripts.ops.bootstrap_local_workspace apply'],
            ),
            ('uv', 'uv', ['uv venv var/venvs/dev --python 3.12']),
        ],
    )
    monkeypatch.setattr(bootstrap_env, 'emit_line', lambda message='': messages.append(message))

    code = bootstrap_env._run(  # noqa: SLF001
        SimpleNamespace(
            tool='legacy',
            venv_dir=None,
            poetry_dir=None,
            python='3.12',
            apply=True,
        )
    )

    assert code == 2
    assert any('print-only' in message for message in messages)
