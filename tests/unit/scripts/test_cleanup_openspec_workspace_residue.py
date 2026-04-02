"""Tests for scripts.maintenance.cleanup_openspec_workspace_residue."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

from scripts.maintenance import cleanup_openspec_workspace_residue as module

# ============================================================================
# Helpers
# ============================================================================


def _make_fileless_change(root: Path, slug: str = 'demo') -> Path:
    folder = root / 'openspec' / 'changes' / slug
    (folder / 'specs' / 'capability').mkdir(parents=True)
    return folder


def _make_file_backed_change(root: Path, slug: str = 'demo') -> Path:
    folder = root / 'openspec' / 'changes' / slug
    (folder / 'specs' / 'capability').mkdir(parents=True)
    (folder / '.openspec.yaml').write_text('schema: demo\ncreated: 2026-04-02\n', encoding='utf-8')
    (folder / 'proposal.md').write_text('# Proposal\n', encoding='utf-8')
    (folder / 'tasks.md').write_text('# Tasks\n', encoding='utf-8')
    (folder / 'specs' / 'capability' / 'spec.md').write_text('# Delta\n', encoding='utf-8')
    return folder


# ============================================================================
# Tests
# ============================================================================


def test_fileless_active_change_dirs_detect_directory_only_shell(tmp_path: Path) -> None:
    shell = _make_fileless_change(tmp_path)

    rows = module._fileless_active_change_dirs(tmp_path)  # noqa: SLF001

    assert rows == [shell]


def test_fileless_active_change_dirs_ignore_file_backed_change(tmp_path: Path) -> None:
    _make_file_backed_change(tmp_path)

    rows = module._fileless_active_change_dirs(tmp_path)  # noqa: SLF001

    assert rows == []


def test_run_strict_fails_when_residue_is_detected(monkeypatch, tmp_path: Path) -> None:
    _make_fileless_change(tmp_path)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    args = SimpleNamespace(
        apply=False,
        strict=True,
        report_path='report.json',
    )
    assert module._run(args) == 1  # noqa: SLF001

    report = json.loads((tmp_path / 'report.json').read_text(encoding='utf-8'))
    assert report['has_residue'] is True
    assert report['before']['fileless_active_change_dirs'] == ['openspec/changes/demo']


def test_run_apply_removes_fileless_shell_and_preserves_file_backed_change(
    monkeypatch, tmp_path: Path
) -> None:
    _make_fileless_change(tmp_path, slug='ghost')
    real_change = _make_file_backed_change(tmp_path, slug='real-change')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    args = SimpleNamespace(
        apply=True,
        strict=False,
        report_path='report.json',
    )
    assert module._run(args) == 0  # noqa: SLF001

    assert not (tmp_path / 'openspec' / 'changes' / 'ghost').exists()
    assert real_change.exists()

    report = json.loads((tmp_path / 'report.json').read_text(encoding='utf-8'))
    assert report['after']['fileless_active_change_dirs'] == []
    assert 'RMDIR openspec/changes/ghost' in report['actions']
