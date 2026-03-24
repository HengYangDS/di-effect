"""Tests for scripts.maintenance.normalize_openspec_archive_layout."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from scripts.maintenance import normalize_openspec_archive_layout as module

# ============================================================================
# Helpers
# ============================================================================


def _capture_lines(monkeypatch):
    lines = []
    monkeypatch.setattr(module, 'emit_line', lines.append)
    return lines


# ============================================================================
# Tests
# ============================================================================


def test_run_reports_planned_migration(monkeypatch, tmp_path):
    archive_path = (
        tmp_path
        / 'openspec'
        / 'changes'
        / 'archive'
        / '2026-03'
        / '2026-03-20-demo.md'
    )
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    archive_path.write_text('# Demo\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(apply=False))  # noqa: SLF001

    assert exit_code == 0
    assert any('Planned OpenSpec archive normalization actions' in line for line in lines)
    assert any('MIGRATE' in line for line in lines)


def test_run_applies_migration(monkeypatch, tmp_path):
    archive_path = (
        tmp_path
        / 'openspec'
        / 'changes'
        / 'archive'
        / '2026-03'
        / '2026-03-20-demo.md'
    )
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    archive_path.write_text('---\ndate: 2026-03-20\n---\n\n# Demo\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(apply=True))  # noqa: SLF001

    assert exit_code == 0
    proposal_path = (
        tmp_path
        / 'openspec'
        / 'changes'
        / 'archive'
        / '2026-03-20-demo'
        / 'proposal.md'
    )
    assert proposal_path.is_file()
    assert any('Applied OpenSpec archive normalization actions' in line for line in lines)


def test_run_check_returns_nonzero_when_legacy_archive_exists(monkeypatch, tmp_path):
    archive_path = (
        tmp_path
        / 'openspec'
        / 'changes'
        / 'archive'
        / '2026-03'
        / '2026-03-20-demo.md'
    )
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    archive_path.write_text('# Demo\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(apply=False, check=True))  # noqa: SLF001

    assert exit_code == 1
    assert any('still require normalization' in line for line in lines)
