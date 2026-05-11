"""Tests for Python blank-line layout checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.cli.layout.python.python_blank_lines as module
from tests._factories import write_text_fixture

# ============================================================================
# Tests
# ============================================================================


def test_collect_consecutive_blank_line_issues_reports_three_blank_lines(tmp_path: Path) -> None:
    target = write_text_fixture(
        tmp_path / 'pkg' / 'bad.py',
        '\n'.join(
            [
                '"""Bad module."""',
                '',
                '',
                '',
                'VALUE = 1',
            ]
        )
        + '\n',
    )

    issues = module._collect_consecutive_blank_line_issues(  # noqa: SLF001
        tmp_path,
        targets=[target],
    )

    assert issues == ['pkg/bad.py:2 has 3 consecutive blank lines; maximum is 2']


def test_collect_consecutive_blank_line_issues_allows_two_blank_lines(tmp_path: Path) -> None:
    target = write_text_fixture(
        tmp_path / 'pkg' / 'ok.py',
        '\n'.join(
            [
                '"""OK module."""',
                '',
                '',
                'VALUE = 1',
            ]
        )
        + '\n',
    )

    issues = module._collect_consecutive_blank_line_issues(  # noqa: SLF001
        tmp_path,
        targets=[target],
    )

    assert issues == []


def test_resolve_explicit_python_files_expands_directories(tmp_path: Path) -> None:
    target = write_text_fixture(tmp_path / 'pkg' / 'ok.py', '"""OK module."""\n')
    write_text_fixture(tmp_path / 'pkg' / 'note.txt', 'not Python\n')

    targets = module._resolve_explicit_python_files(tmp_path, [Path('pkg')])  # noqa: SLF001

    assert targets == [target.resolve()]
