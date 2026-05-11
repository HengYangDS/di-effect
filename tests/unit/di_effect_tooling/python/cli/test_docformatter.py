"""Tests for the package-owned docformatter runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.python.cli.docformatter as run_docformatter
from tests._factories import argv_tail_args
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_skips_on_unsupported_python(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_docformatter.sys, 'version_info', (3, 14, 0))
    messages = capture_emit_lines(monkeypatch, run_docformatter)

    code = run_docformatter.run(argv_tail_args('packages/demo.py'))

    assert code == 0
    assert messages == ['Docformatter skipped: unsupported Python version >= 3.14']


def test_run_returns_one_when_docformatter_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_docformatter.sys, 'version_info', (3, 12, 0))
    monkeypatch.setattr(run_docformatter, 'require_module', lambda *_args, **_kwargs: False)

    code = run_docformatter.run(argv_tail_args())

    assert code == 1


def test_run_executes_docformatter_with_cli_tail(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    monkeypatch.setattr(run_docformatter.sys, 'version_info', (3, 12, 0))
    monkeypatch.setattr(run_docformatter.sys, 'executable', '/usr/bin/python3')
    monkeypatch.setattr(run_docformatter, 'require_module', lambda *_args, **_kwargs: True)
    monkeypatch.setattr(run_docformatter, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        run_docformatter,
        'run_labeled_command',
        lambda label, command, cwd: (
            captured.update(
                {
                    'label': label,
                    'command': list(command),
                    'cwd': cwd,
                }
            )
            or 17
        ),
    )

    code = run_docformatter.run(argv_tail_args('--check', 'packages/demo.py'))

    assert code == 17
    assert captured == {
        'label': 'Running docformatter',
        'command': [
            '/usr/bin/python3',
            '-m',
            'docformatter',
            '--in-place',
            '--config',
            'pyproject.toml',
            '--check',
            'packages/demo.py',
        ],
        'cwd': tmp_path,
    }
