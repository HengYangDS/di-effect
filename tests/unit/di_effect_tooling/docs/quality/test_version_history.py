"""Tests for Version History semantic validation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.quality.version_history as module
from tests._docs_reporting_checks_support import assert_check_success
from tests._docs_reporting_checks_support import assert_failure_metadata
from tests._docs_reporting_checks_support import capture_lines
from tests._docs_reporting_checks_support import capture_reports
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


def _version_history(rows: str) -> str:
    return '\n'.join(
        [
            '# Guide',
            '',
            '## Version History',
            '',
            '| Version | Date       | Change |',
            '| ------- | ---------- | ------ |',
            rows,
            '',
        ]
    )


# ============================================================================
# Tests
# ============================================================================


def test_version_history_accepts_newest_first_table(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = _write(
        tmp_path / 'docs' / 'guide.md',
        _version_history(
            '\n'.join(
                [
                    '| 1.2     | 2026-05-14 | Update |',
                    '| 1.1     | 2026-05-13 | Update |',
                    '| 1.0     | 2026-05-12 | Initial |',
                ]
            )
        ),
    )
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace(paths=[path]))

    assert exit_code == 0
    assert_check_success(messages, 'Version history', detail='1 markdown file(s) scanned')


def test_version_history_rejects_duplicate_and_ascending_rows(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = _write(
        tmp_path / 'docs' / 'guide.md',
        _version_history(
            '\n'.join(
                [
                    '| 1.1     | 2026-05-13 | Update |',
                    '| 1.2     | 2026-05-14 | Update |',
                    '| 1.1     | 2026-05-12 | Duplicate |',
                ]
            )
        ),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace(paths=[path]))

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Version history')
    assert (
        'docs/guide.md:8: Version History must list newest versions first; 1.2 follows 1.1'
        in report
    )
    assert (
        'docs/guide.md:8: Version History dates must be newest first; 2026-05-14 follows 2026-05-13'
        in report
    )
    assert 'docs/guide.md:9: duplicate Version History row 1.1' in report
