"""Tests for the import style CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.imports.style as module
from di_effect_compat.runtime.attrs import evolve
from di_effect_stdlib.io.text import write_text
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_reports

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    """Write one UTF-8 test file."""
    write_text(path, content, encoding='utf-8', ensure_parent=True)
    return path


# ============================================================================
# Tests
# ============================================================================


def test_main_reports_style_violations(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _write(
        tmp_path / 'demo.py',
        '\n'.join(
            [
                'from urllib import request as urllib_request',
                '_ = urllib_request.urlopen',
                '',
            ]
        ),
    )
    reports = capture_reports(monkeypatch)

    patched_check = evolve(module.CLI_CHECK, resolve_root=lambda: tmp_path)
    monkeypatch.setattr(module, 'CLI_CHECK', patched_check)
    monkeypatch.setattr(module, 'main', patched_check)

    exit_code = module.main(['demo.py'])

    assert exit_code == 1
    assert len(reports) == 1
    rendered, kwargs = reports[0]
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == module.get_check_title()
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']
    assert 'demo.py:1:' in rendered
    assert 'module namespace imports must use' in rendered.lower()
