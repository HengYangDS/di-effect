"""Tests for INI syntax policy scanning."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.checks.root_issue_check as root_issue_check_module
import di_effect_tooling.repo.policy.checks.cli.config.ini_syntax as module
from di_effect_compat.runtime.attrs import evolve
from di_effect_tooling.repo.policy.checks.cli.config.ini_syntax import collect_ini_syntax_issues
from tests.unit.di_effect_tooling.support.reporting import capture_issue_check_calls

# ============================================================================
# Tests
# ============================================================================


def test_ini_syntax_scan_skips_policy_declared_non_configparser_surfaces(
    tmp_path: Path,
) -> None:
    """Policy-declared skips must not leak third-party or Vale dialect files into parsing."""
    root_bad = tmp_path / 'bad.ini'
    root_bad.write_text('bare = value\n', encoding='utf-8')
    vale_config = tmp_path / '.config' / 'lint' / 'prose' / 'vale.ini'
    vale_config.parent.mkdir(parents=True)
    vale_config.write_text(
        'StylesPath = styles\n\n[*]\nBasedOnStyles = project\n', encoding='utf-8'
    )
    pixi_config = tmp_path / '.pixi' / 'envs' / 'default' / 'lib' / 'tool.cfg'
    pixi_config.parent.mkdir(parents=True)
    pixi_config.write_text('width = 800\n', encoding='utf-8')

    issues = collect_ini_syntax_issues(tmp_path)

    assert issues == [
        f"bad.ini: File contains no section headers.\nfile: '{root_bad.as_posix()}', line: 1\n'bare = value\\n'"
    ]


def test_ini_syntax_scan_accepts_configparser_compatible_files(tmp_path: Path) -> None:
    """Standard INI files remain governed by configparser syntax."""
    config = tmp_path / 'ok.cfg'
    config.write_text('[tool]\nname = demo\n', encoding='utf-8')

    assert collect_ini_syntax_issues(tmp_path) == []


def test_ini_syntax_main_passes_positional_paths_to_declared_check(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """The command surface delegates path arguments through the shared RootIssueCheck owner."""
    bad = tmp_path / 'selected.ini'
    bad.write_text('bare = value\n', encoding='utf-8')
    ignored = tmp_path / 'ignored.ini'
    ignored.write_text('also = invalid\n', encoding='utf-8')
    calls = capture_issue_check_calls(monkeypatch, root_issue_check_module)
    patched_check = evolve(module.CLI_CHECK, resolve_root=lambda: tmp_path)
    monkeypatch.setattr(module, 'CLI_CHECK', patched_check)
    monkeypatch.setattr(module, 'main', patched_check)

    assert module.main(['selected.ini']) == 1

    assert len(calls) == 1
    title, subject, kwargs = calls[0]
    assert title == 'INI syntax'
    assert subject == tmp_path
    assert kwargs['collect_issues'](subject) == [
        f"selected.ini: File contains no section headers.\nfile: '{bad.as_posix()}', line: 1\n'bare = value\\n'"
    ]
