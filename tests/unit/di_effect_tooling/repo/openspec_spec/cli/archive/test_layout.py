"""Tests for OpenSpec archive-layout validation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.openspec_spec.cli.archive.layout import collect_archive_layout_issues
from di_effect_tooling.repo.openspec_spec.cli.archive.layout import (
    normalize_archive_directory_names,
)
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _write_archive_tasks(root: Path, tasks_text: str, *, dirname: str = '2026-05-16-demo') -> None:
    change_dir = root / 'openspec' / 'changes' / 'archive' / dirname
    write_text_fixture(change_dir / '.openspec.yaml', 'schema: di-effect-spec-driven\n')
    write_text_fixture(change_dir / 'proposal.md', '# Proposal: demo\n')
    write_text_fixture(change_dir / 'tasks.md', tasks_text)


# ============================================================================
# Tests
# ============================================================================


def test_collect_archive_layout_issues_accepts_complete_archived_tasks(
    tmp_path: Path,
) -> None:
    _write_archive_tasks(
        tmp_path,
        '# Tasks: demo\n\n## Status\n\n- State: archived\n- Progress: 1/1 completed\n- Last Updated: 2026-05-16\n\n- [x] Done\n',
    )

    assert collect_archive_layout_issues(tmp_path) == []


def test_collect_archive_layout_issues_reports_incomplete_archived_tasks(
    tmp_path: Path,
) -> None:
    _write_archive_tasks(
        tmp_path,
        '# Tasks: demo\n\n## Status\n\n- State: active\n- Progress: 1/2 completed\n- Last Updated: 2026-05-16\n\n- [x] Done\n- [ ] Pending\n',
    )

    issues = collect_archive_layout_issues(tmp_path)

    assert any('must declare State: archived' in issue for issue in issues)
    assert any('checklist is incomplete' in issue for issue in issues)


def test_collect_archive_layout_issues_reports_missing_status_block(
    tmp_path: Path,
) -> None:
    _write_archive_tasks(tmp_path, '# Tasks: demo\n\n- [x] Done\n')

    issues = collect_archive_layout_issues(tmp_path)

    assert any('missing Status section' in issue for issue in issues)
    assert any('missing Progress status line' in issue for issue in issues)


def test_collect_archive_layout_issues_reports_redundant_compact_date_segment(
    tmp_path: Path,
) -> None:
    _write_archive_tasks(
        tmp_path,
        '# Tasks: demo\n\n## Status\n\n- State: archived\n- Progress: 1/1 completed\n- Last Updated: 2026-05-16\n\n- [x] Done\n',
        dirname='2026-05-16-demo-20260516-push-fix',
    )

    issues = collect_archive_layout_issues(tmp_path)

    assert issues == [
        'archive change directory repeats compact date segment: '
        'openspec/changes/archive/2026-05-16-demo-20260516-push-fix -> '
        'openspec/changes/archive/2026-05-16-demo-push-fix'
    ]


def test_normalize_archive_directory_names_renames_redundant_compact_date_segment(
    tmp_path: Path,
) -> None:
    _write_archive_tasks(
        tmp_path,
        '# Tasks: demo\n\n## Status\n\n- State: archived\n- Progress: 1/1 completed\n- Last Updated: 2026-05-16\n\n- [x] Done\n',
        dirname='2026-05-16-demo-20260516-push-fix',
    )

    renamed = normalize_archive_directory_names(tmp_path)

    assert renamed == [
        'openspec/changes/archive/2026-05-16-demo-20260516-push-fix -> '
        'openspec/changes/archive/2026-05-16-demo-push-fix'
    ]
    assert (tmp_path / 'openspec' / 'changes' / 'archive' / '2026-05-16-demo-push-fix').is_dir()
    assert collect_archive_layout_issues(tmp_path) == []
