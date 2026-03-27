"""Tests for di_effect_tooling.repo.openspec_tasks_status."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_tasks_status as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_read_openspec_tasks_status_returns_missing_status_for_missing_file(
    tmp_path: Path,
) -> None:
    status = module.read_openspec_tasks_status(tmp_path / 'tasks.md')

    assert status.exists is False
    assert status.has_status_section is False
    assert status.has_progress is False
    assert status.state is None


def test_parse_openspec_tasks_status_parses_checklist_progress_and_state() -> None:
    status = module.parse_openspec_tasks_status(
        '\n'.join(
            [
                '# Tasks: Demo',
                '',
                '## Status',
                '',
                '- State: implemented',
                '- Progress: 1/2 completed',
                '- Last Updated: 2026-03-27',
                '',
                '## 1. Work',
                '',
                '- [x] 1.1 Done',
                '- [ ] 1.2 Pending',
                '',
            ]
        )
    )

    assert status.exists is True
    assert status.has_status_section is True
    assert status.has_last_updated is True
    assert status.state == 'implemented'
    assert status.state_normalized == 'implemented'
    assert status.checked_count == 1
    assert status.total_count == 2
    assert status.progress_done == 1
    assert status.progress_total == 2
    assert status.has_checklist is True
    assert status.progress_matches_checklist is True
    assert status.checklist_is_complete is False
    assert status.progress_is_complete is False


def test_parse_openspec_tasks_status_detects_archived_complete_state() -> None:
    status = module.parse_openspec_tasks_status(
        '\n'.join(
            [
                '# Tasks: Demo',
                '',
                '## Status',
                '',
                '- State: archived',
                '- Progress: 2/2 completed',
                '- Last Updated: 2026-03-27',
                '',
                '## Completed Work',
                '',
                '- [x] 1.1 Done',
                '- [x] 1.2 Done',
                '',
            ]
        )
    )

    assert status.is_archived is True
    assert status.checklist_is_complete is True
    assert status.progress_is_complete is True
    assert status.progress_matches_checklist is True


def test_parse_openspec_tasks_status_reports_mismatched_progress() -> None:
    status = module.parse_openspec_tasks_status(
        '\n'.join(
            [
                '# Tasks: Demo',
                '',
                '## Status',
                '',
                '- State: implemented',
                '- Progress: 2/2 completed',
                '',
                '## 1. Work',
                '',
                '- [x] 1.1 Done',
                '- [ ] 1.2 Pending',
                '',
            ]
        )
    )

    assert status.has_progress is True
    assert status.progress_matches_checklist is False
    assert status.progress_is_complete is True


def test_read_openspec_tasks_status_reads_utf8_sig(tmp_path: Path) -> None:
    tasks_path = tmp_path / 'tasks.md'
    tasks_path.write_text(
        '\ufeff# Tasks: Demo\n\n## Status\n\n- State: archived\n- Progress: 0/0 completed\n',
        encoding='utf-8',
    )

    status = module.read_openspec_tasks_status(tasks_path)

    assert status.exists is True
    assert status.is_archived is True
    assert status.progress_is_complete is True
