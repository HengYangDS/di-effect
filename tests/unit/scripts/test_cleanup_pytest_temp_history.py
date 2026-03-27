"""Tests for scripts.maintenance.cleanup_pytest_temp_history."""

# ============================================================================
# Imports
# ============================================================================

import os
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from scripts.maintenance import cleanup_pytest_temp_history as cleanup

# ============================================================================
# Helpers
# ============================================================================


def _touch_dir(path: Path, *, mtime: Optional[float] = None) -> None:
    path.mkdir(parents=True, exist_ok=True)
    if mtime is not None:
        os.utime(str(path), (mtime, mtime))


# ============================================================================
# Tests
# ============================================================================


def test_collect_stale_run_dirs_filters_non_run_and_fresh_dirs(tmp_path: Path):
    target = tmp_path / 'var' / 'tmp' / 'pytest'
    stale = target / 'run-100-200'
    fresh = target / 'run-101-201'
    manual = target / 'manual-cache'
    now = time.time()
    _touch_dir(stale, mtime=now - 120)
    _touch_dir(fresh, mtime=now - 10)
    _touch_dir(manual, mtime=now - 120)

    result = cleanup._collect_stale_run_dirs(  # noqa: SLF001
        target,
        stale_after_seconds=60,
        now=now,
    )

    assert result == [stale]


def test_run_dry_run_reports_stale_dirs_without_deleting(monkeypatch, tmp_path: Path):
    lines = []
    stale = tmp_path / 'var' / 'tmp' / 'pytest' / 'run-100-200'
    _touch_dir(stale, mtime=time.time() - 120)
    monkeypatch.setattr(cleanup, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(cleanup, 'emit_line', lines.append)

    result = cleanup._run(  # noqa: SLF001
        SimpleNamespace(
            apply=False,
            target='var/tmp/pytest',
            stale_after_seconds=60,
        )
    )

    assert result == 0
    assert stale.exists()
    assert lines == [
        'Stale pytest run directories detected:',
        '- var/tmp/pytest/run-100-200',
        'Dry-run mode enabled; no directories removed.',
    ]


def test_run_apply_removes_stale_dirs(monkeypatch, tmp_path: Path):
    lines = []
    stale = tmp_path / 'var' / 'tmp' / 'pytest' / 'run-100-200'
    _touch_dir(stale, mtime=time.time() - 120)
    monkeypatch.setattr(cleanup, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(cleanup, 'emit_line', lines.append)

    result = cleanup._run(  # noqa: SLF001
        SimpleNamespace(
            apply=True,
            target='var/tmp/pytest',
            stale_after_seconds=60,
        )
    )

    assert result == 0
    assert not stale.exists()
    assert lines[-1] == 'Removed var/tmp/pytest/run-100-200'


def test_run_apply_reports_failed_removals(monkeypatch, tmp_path: Path):
    lines = []
    stale = tmp_path / 'var' / 'tmp' / 'pytest' / 'run-100-200'
    _touch_dir(stale)
    monkeypatch.setattr(cleanup, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(cleanup, 'emit_line', lines.append)
    monkeypatch.setattr(cleanup, '_collect_stale_run_dirs', lambda *_a, **_k: [stale])  # noqa: SLF001
    monkeypatch.setattr(cleanup, '_remove_run_dir', lambda _path: False)  # noqa: SLF001

    result = cleanup._run(  # noqa: SLF001
        SimpleNamespace(
            apply=True,
            target='var/tmp/pytest',
            stale_after_seconds=60,
        )
    )

    assert result == 1
    assert lines[-1] == 'Failed to remove var/tmp/pytest/run-100-200'
