"""Tests for docs metadata add-dates maintenance script."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path

import pytest

import di_effect_tooling.docs.metadata.add_dates as add_dates
from tests._factories import capture_write_text_path

# ============================================================================
# Tests
# ============================================================================


def test_resolve_last_modified_iso_uses_shared_history_runtime(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = tmp_path / 'docs' / 'ssot' / 'guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Guide\n', encoding='utf-8')

    monkeypatch.setattr(add_dates, 'REPO_ROOT', tmp_path)
    monkeypatch.setattr(
        add_dates,
        'resolve_git_last_modified_date',
        lambda path, root: date(2026, 4, 1),
    )

    assert add_dates._resolve_last_modified_iso(target) == '2026-04-01'  # noqa: SLF001


def test_resolve_last_modified_iso_falls_back_to_today(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = tmp_path / 'docs' / 'ssot' / 'guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('# Guide\n', encoding='utf-8')

    monkeypatch.setattr(add_dates, 'REPO_ROOT', tmp_path)
    monkeypatch.setattr(add_dates, 'resolve_git_last_modified_date', lambda path, root: None)
    monkeypatch.setattr(add_dates, 'utc_today_iso', lambda: '2026-04-17')

    assert add_dates._resolve_last_modified_iso(target) == '2026-04-17'  # noqa: SLF001


def test_process_file_inserts_last_updated_after_status(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = tmp_path / 'guide.md'
    target.write_text('# Guide\n\n- **Status**: Draft\n\nBody.\n', encoding='utf-8')

    monkeypatch.setattr(add_dates, '_resolve_last_modified_iso', lambda path: '2026-04-17')

    assert add_dates._process_file(target) is True  # noqa: SLF001
    assert target.read_text(encoding='utf-8') == (
        '# Guide\n\n- **Status**: Draft\n- **Last Updated**: 2026-04-17\n\nBody.\n'
    )


def test_process_file_check_only_reports_change_without_writing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = tmp_path / 'guide.md'
    original = '# Guide\n\n- **Status**: Draft\n\nBody.\n'
    target.write_text(original, encoding='utf-8')

    monkeypatch.setattr(add_dates, '_resolve_last_modified_iso', lambda path: '2026-04-17')

    assert add_dates._process_file(target, check_only=True) is True  # noqa: SLF001
    assert target.read_text(encoding='utf-8') == original


def test_process_file_skips_when_last_updated_already_present(tmp_path: Path) -> None:
    target = tmp_path / 'guide.md'
    original = '# Guide\n\n- **Status**: Draft\n- **Last Updated**: 2026-04-17\n\nBody.\n'
    target.write_text(original, encoding='utf-8')

    assert add_dates._process_file(target) is False  # noqa: SLF001
    assert target.read_text(encoding='utf-8') == original


def test_process_file_writes_via_shared_text_helper(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = tmp_path / 'guide.md'
    target.write_text('# Guide\n\n- **Status**: Draft\n\nBody.\n', encoding='utf-8')
    captured = {}

    monkeypatch.setattr(add_dates, '_resolve_last_modified_iso', lambda _path: '2026-04-17')

    monkeypatch.setattr(add_dates, 'write_text_path', capture_write_text_path(captured))

    assert add_dates._process_file(target) is True  # noqa: SLF001
    assert captured == {
        'path': target,
        'content': '# Guide\n\n- **Status**: Draft\n- **Last Updated**: 2026-04-17\n\nBody.\n',
        'kwargs': {'encoding': 'utf-8', 'newline': '\n'},
    }
