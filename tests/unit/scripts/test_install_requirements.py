"""Tests for the install-requirements CLI shell."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import sys
from pathlib import Path

from scripts.env import install_requirements

# ============================================================================
# Tests
# ============================================================================


def test_run_cli_keeps_legacy_kwargs_compatible(monkeypatch) -> None:
    calls = {}

    def _fake_run_cli(args) -> int:
        calls['args'] = args
        return 23

    monkeypatch.setattr(install_requirements, '_run_cli', _fake_run_cli)

    code = install_requirements.run_cli(
        ctx=object(),
        group='dev',
        repo_root='/repo',
        python_cmd='python3.12',
        installer='uv-sync',
        require_lock=True,
        prefer_txt=False,
        upgrade_pip=True,
        print_path=True,
        dry_run=True,
        config_path='ignored.toml',
        config_section='requirements.dev',
        log_json=True,
    )

    assert code == 23
    assert calls['args'].group == 'dev'
    assert calls['args'].repo_root == '/repo'
    assert calls['args'].python_cmd == 'python3.12'
    assert calls['args'].installer == 'uv-sync'
    assert calls['args'].require_lock is True
    assert calls['args'].upgrade_pip is True
    assert calls['args'].print_path is True
    assert calls['args'].dry_run is True


def test_main_dry_run_prints_lock_first_command(tmp_path: Path, capsys):
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.lock').write_text('lock\n', encoding='utf-8')

    code = install_requirements.main(
        [
            '--repo-root',
            str(tmp_path),
            '--group',
            'dev',
            '--require-lock',
            '--upgrade-pip',
            '--dry-run',
        ]
    )

    captured = capsys.readouterr()
    assert code == 0
    assert 'pip install --disable-pip-version-check --upgrade' in captured.out
    assert 'requirements-dev.lock' in captured.out


def test_main_returns_error_when_required_lock_missing(tmp_path: Path, capsys):
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    (requirements_dir / 'requirements-dev.txt').write_text('txt\n', encoding='utf-8')

    code = install_requirements.main(
        [
            '--repo-root',
            str(tmp_path),
            '--group',
            'dev',
            '--require-lock',
        ]
    )

    captured = capsys.readouterr()
    assert code == 1
    assert 'requirements-dev.lock' in captured.err


def test_main_runs_without_cli_runtime_imports() -> None:
    root = Path(__file__).resolve().parents[3]
    code = '\n'.join(
        (
            'import importlib.abc',
            'import sys',
            '',
            'class _BlockCliRuntime(importlib.abc.MetaPathFinder):',
            '    def find_spec(self, fullname, path=None, target=None):',
            '        blocked = (',
            '            fullname == "di_effect_tooling.cli",',
            '            fullname.startswith("di_effect_tooling.cli."),',
            '            fullname == "click",',
            '            fullname.startswith("click."),',
            '            fullname == "typer",',
            '            fullname.startswith("typer."),',
            '        )',
            '        if any(blocked):',
            '            raise ModuleNotFoundError(fullname)',
            '        return None',
            '',
            'sys.meta_path.insert(0, _BlockCliRuntime())',
            'from scripts.env import install_requirements as module',
            'raise SystemExit(',
            '    module.main([',
            '        "--group",',
            '        "dev",',
            '        "--print-path",',
            '        "--dry-run",',
            '        "--config",',
            '        "ignored.toml",',
            '        "--config-section",',
            '        "requirements.dev",',
            '        "--log-json",',
            '    ])',
            ')',
        )
    )

    result = subprocess.run(
        [sys.executable, '-c', code],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert '.config/requirements/requirements-dev.lock' in result.stdout
