"""Tests for the install-requirements CLI."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

import pytest

import di_effect_tooling.repo.requirements.__main__ as requirements_main
import di_effect_tooling.repo.requirements.control as requirements_control
from di_effect_stdlib.io.text import write_text
from tests.unit.di_effect_tooling.support.entrypoints import run_capture

# ============================================================================
# Tests
# ============================================================================


def test_main_dry_run_prints_lock_first_command(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert requirements_main.__file__ is not None
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    write_text(requirements_dir / 'requirements-dev.lock', 'lock\n')

    result = run_capture(
        [
            sys.executable,
            'packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/__main__.py',
            '--repo-root',
            str(tmp_path),
            '--group',
            'dev',
            '--require-lock',
            '--upgrade-pip',
            '--dry-run',
        ],
    )

    captured = capsys.readouterr()
    assert result.returncode == 0
    assert 'pip install --disable-pip-version-check --upgrade' in (result.stdout + captured.out)
    assert 'requirements-dev.lock' in (result.stdout + captured.out)


def test_main_returns_error_when_required_lock_missing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert requirements_main.__file__ is not None
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    write_text(requirements_dir / 'requirements-dev.txt', 'txt\n')

    result = run_capture(
        [
            sys.executable,
            'packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/__main__.py',
            '--repo-root',
            str(tmp_path),
            '--group',
            'dev',
            '--require-lock',
        ],
    )

    captured = capsys.readouterr()
    assert result.returncode == 1
    assert 'requirements-dev.lock' in (result.stderr + captured.err)


def test_control_parser_defaults_to_bootstrap_shell_prog() -> None:
    assert requirements_control.build_parser().prog == 'di-effect env install'
