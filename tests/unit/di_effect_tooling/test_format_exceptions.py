"""Tests for format exception registry helpers."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date

from di_effect_tooling.format import exceptions as format_exceptions

# ============================================================================
# Tests
# ============================================================================


def test_build_format_exception_report_valid(tmp_path):
    registry = tmp_path / '.config' / 'tooling' / 'repo' / 'format_exceptions.toml'
    registry.parent.mkdir(parents=True, exist_ok=True)
    registry.write_text(
        '\n'.join(
            [
                '[[exceptions]]',
                'path = "docs/ssot/.size_exemptions.txt"',
                'format = "txt"',
                'owner = "architecture-committee"',
                'reason = "Approved plain-text list."',
                'expires_on = "2026-12-31"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    report = format_exceptions.build_format_exception_report(
        tmp_path,
        today=date(2026, 3, 5),
        policy_txt_files=('docs/ssot/.size_exemptions.txt',),
    )

    assert report['issues'] == []
    assert report['expired'] == []
    assert len(report['entries']) == 1


def test_build_format_exception_report_marks_expired(tmp_path):
    registry = tmp_path / '.config' / 'tooling' / 'repo' / 'format_exceptions.toml'
    registry.parent.mkdir(parents=True, exist_ok=True)
    registry.write_text(
        '\n'.join(
            [
                '[[exceptions]]',
                'path = "docs/ssot/.size_exemptions.txt"',
                'format = "txt"',
                'owner = "architecture-committee"',
                'reason = "Approved plain-text list."',
                'expires_on = "2025-12-31"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    report = format_exceptions.build_format_exception_report(
        tmp_path,
        today=date(2026, 3, 5),
        policy_txt_files=('docs/ssot/.size_exemptions.txt',),
    )

    assert report['issues'] == []
    assert len(report['expired']) == 1
    assert report['expired'][0]['path'] == 'docs/ssot/.size_exemptions.txt'


def test_build_format_exception_report_missing_registry(tmp_path):
    report = format_exceptions.build_format_exception_report(
        tmp_path,
        today=date(2026, 3, 5),
        policy_txt_files=('docs/ssot/.size_exemptions.txt',),
    )
    assert any('Missing format exception registry' in issue for issue in report['issues'])
