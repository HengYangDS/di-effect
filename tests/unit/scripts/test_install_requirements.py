"""Tests for the install-requirements CLI shell."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

from di_effect_stdlib.io.text import write_text
from scripts.env import install_requirements

# ============================================================================
# Tests
# ============================================================================


def test_main_dry_run_prints_lock_first_command(tmp_path: Path, capsys):
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    write_text(requirements_dir / 'requirements-dev.lock', 'lock\n')

    orig_argv = sys.argv
    sys.argv = [
        'install_requirements',
        '--repo-root',
        str(tmp_path),
        '--group',
        'dev',
        '--require-lock',
        '--upgrade-pip',
        '--dry-run',
    ]
    try:
        code = install_requirements.main()
    finally:
        sys.argv = orig_argv

    captured = capsys.readouterr()
    assert code == 0
    assert 'pip install --disable-pip-version-check --upgrade' in captured.out
    assert 'requirements-dev.lock' in captured.out


def test_main_returns_error_when_required_lock_missing(tmp_path: Path, capsys):
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True, exist_ok=True)
    write_text(requirements_dir / 'requirements-dev.txt', 'txt\n')

    orig_argv = sys.argv
    sys.argv = [
        'install_requirements',
        '--repo-root',
        str(tmp_path),
        '--group',
        'dev',
        '--require-lock',
    ]
    try:
        code = install_requirements.main()
    finally:
        sys.argv = orig_argv

    captured = capsys.readouterr()
    assert code == 1
    assert 'requirements-dev.lock' in captured.err
