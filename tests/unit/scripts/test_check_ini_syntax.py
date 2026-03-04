"""Tests for scripts.checks.check_ini_syntax."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_ini_syntax as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_accepts_valid_ini(tmp_path: Path):
    ini_path = tmp_path / 'tox.ini'
    ini_path.write_text('[tox]\nenvlist = py312\n', encoding='utf-8')
    issues = module._collect_issues([ini_path], tmp_path)  # noqa: SLF001
    assert issues == []


def test_collect_issues_reports_invalid_ini(tmp_path: Path):
    ini_path = tmp_path / 'broken.ini'
    ini_path.write_text('[section\nname = value\n', encoding='utf-8')
    issues = module._collect_issues([ini_path], tmp_path)  # noqa: SLF001
    assert len(issues) == 1
    assert issues[0].startswith('broken.ini:')


def test_collect_issues_accepts_flat_key_value_ini(tmp_path: Path):
    ini_path = tmp_path / 'vale.ini'
    ini_path.write_text('StylesPath = ./styles\nMinAlertLevel = warning\n', encoding='utf-8')
    issues = module._collect_issues([ini_path], tmp_path)  # noqa: SLF001
    assert issues == []


def test_resolve_targets_filters_non_ini_files(tmp_path: Path):
    ini_path = tmp_path / 'a.ini'
    txt_path = tmp_path / 'a.txt'
    ini_path.write_text('[x]\ny=1\n', encoding='utf-8')
    txt_path.write_text('x', encoding='utf-8')
    targets = module._resolve_targets(tmp_path, [str(ini_path), str(txt_path)])  # noqa: SLF001
    assert targets == [ini_path.resolve()]
