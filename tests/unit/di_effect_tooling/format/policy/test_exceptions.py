"""Tests for format exception registry helpers."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path

import di_effect_tooling.format.policy.exceptions as format_exceptions
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_build_format_exception_report_valid(tmp_path: Path) -> None:
    registry = tmp_path / '.config' / 'tooling' / 'repo' / 'format_exceptions.toml'
    registry.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        registry,
        '\n'.join(
            [
                '[[exceptions]]',
                'path = "docs/special.txt"',
                'format = "txt"',
                'owner = "architecture-committee"',
                'reason = "Approved plain-text list."',
                'expires_on = "2026-12-31"',
            ]
        )
        + '\n',
    )

    report = format_exceptions.build_format_exception_report(
        tmp_path,
        today=date(2026, 3, 5),
        policy_txt_files=('docs/special.txt',),
    )

    assert report['issues'] == []
    assert report['expired'] == []
    assert len(report['entries']) == 1


def test_build_format_exception_report_marks_expired(tmp_path: Path) -> None:
    registry = tmp_path / '.config' / 'tooling' / 'repo' / 'format_exceptions.toml'
    registry.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        registry,
        '\n'.join(
            [
                '[[exceptions]]',
                'path = "docs/special.txt"',
                'format = "txt"',
                'owner = "architecture-committee"',
                'reason = "Approved plain-text list."',
                'expires_on = "2025-12-31"',
            ]
        )
        + '\n',
    )

    report = format_exceptions.build_format_exception_report(
        tmp_path,
        today=date(2026, 3, 5),
        policy_txt_files=('docs/special.txt',),
    )

    assert report['issues'] == []
    assert len(report['expired']) == 1
    assert report['expired'][0]['path'] == 'docs/special.txt'


def test_build_format_exception_report_missing_registry_is_ok_without_policy_txt(
    tmp_path: Path,
) -> None:
    report = format_exceptions.build_format_exception_report(
        tmp_path,
        today=date(2026, 3, 5),
        policy_txt_files=(),
    )
    assert report['issues'] == []


def test_build_format_exception_report_missing_registry_reports_policy_txt_gap(
    tmp_path: Path,
) -> None:
    report = format_exceptions.build_format_exception_report(
        tmp_path,
        today=date(2026, 3, 5),
        policy_txt_files=('docs/special.txt',),
    )
    assert any('Missing format exception registry' in issue for issue in report['issues'])


def test_build_format_exception_report_normalizes_windows_style_registry_path(
    tmp_path: Path,
) -> None:
    registry = tmp_path / '.config' / 'tooling' / 'repo' / 'format_exceptions.toml'
    registry.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        registry,
        '\n'.join(
            [
                '[[exceptions]]',
                r"path = '.\docs\special.txt'",
                'format = "txt"',
                'owner = "architecture-committee"',
                'reason = "Approved plain-text list."',
                'expires_on = "2026-12-31"',
            ]
        )
        + '\n',
    )

    report = format_exceptions.build_format_exception_report(
        tmp_path,
        today=date(2026, 3, 5),
        policy_txt_files=('docs/special.txt',),
    )

    assert report['issues'] == []
    assert report['entries'][0]['path'] == 'docs/special.txt'
