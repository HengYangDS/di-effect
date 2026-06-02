"""Tests for Python blank-line layout checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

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


def test_run_projects_cyclopts_payload_to_changed_scope_args(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def _fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module, '_run_python_blank_lines_check', _fake_run)

    exit_code = module.run(Path('pkg'), changed_only=True, base='origin/dev', head='HEAD')

    assert exit_code == 0
    assert len(captured) == 1
    args = captured[0]
    assert args.changed_only is True
    assert args.base == 'origin/dev'
    assert args.head == 'HEAD'
    assert args.paths == ('pkg',)
