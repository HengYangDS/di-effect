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
    archive_path = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03' / '2026-03-20-demo.md'
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    archive_path.write_text('# Demo\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(apply=False))  # noqa: SLF001

    assert exit_code == 0
    assert any('Planned OpenSpec archive cleanup actions' in line for line in lines)
    assert any('MIGRATE' in line for line in lines)


def test_run_applies_migration(monkeypatch, tmp_path):
    archive_path = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03' / '2026-03-20-demo.md'
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    archive_path.write_text('---\ndate: 2026-03-20\n---\n\n# Demo\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(apply=True))  # noqa: SLF001

    assert exit_code == 0
    proposal_path = (
        tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-20-demo' / 'proposal.md'
    )
    tasks_path = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-20-demo' / 'tasks.md'
    assert proposal_path.is_file()
    assert tasks_path.is_file()
    assert not (
        tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03' / '2026-03-20-demo.md'
    ).exists()
    assert any('Applied OpenSpec archive cleanup actions' in line for line in lines)


def test_run_check_returns_nonzero_when_legacy_archive_exists(monkeypatch, tmp_path):
    archive_path = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03' / '2026-03-20-demo.md'
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    archive_path.write_text('# Demo\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(apply=False, check=True))  # noqa: SLF001

    assert exit_code == 1
    assert any('still requires cleanup' in line for line in lines)


def test_run_check_passes_after_apply_prunes_redirect(monkeypatch, tmp_path):
    archive_path = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03' / '2026-03-20-demo.md'
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    archive_path.write_text('---\ndate: 2026-03-20\n---\n\n# Demo\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    assert module._run(SimpleNamespace(apply=True)) == 0  # noqa: SLF001

    lines = _capture_lines(monkeypatch)
    exit_code = module._run(SimpleNamespace(apply=False, check=True))  # noqa: SLF001

    assert exit_code == 0
    assert any('OpenSpec archive layout is fully canonical.' in line for line in lines)


def test_run_check_returns_nonzero_when_archive_tasks_missing(monkeypatch, tmp_path):
    archive_path = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-20-demo'
    archive_path.mkdir(parents=True, exist_ok=True)
    (archive_path / 'proposal.md').write_text('# Demo\n', encoding='utf-8')
    (archive_path / '.openspec.yaml').write_text('schema: spec-driven\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(apply=False, check=True))  # noqa: SLF001

    assert exit_code == 1
    assert any('MATERIALIZE' in line for line in lines)


def test_run_check_reports_status_sync_and_noncanonical_archive_dir(monkeypatch, tmp_path):
    archive_path = tmp_path / 'openspec' / 'changes' / 'archive' / 'e2e-demo-20260320-01'
    archive_path.mkdir(parents=True, exist_ok=True)
    (archive_path / 'proposal.md').write_text('# Demo\n', encoding='utf-8')
    (archive_path / '.openspec.yaml').write_text('schema: spec-driven\n', encoding='utf-8')
    (archive_path / 'tasks.md').write_text(
        '\n'.join(
            [
                '# Tasks: Demo',
                '',
                '## Status',
                '',
                '- State: implemented',
                '- Progress: 1/1 completed',
                '',
                '## 1. Validation',
                '',
                '- [x] 1.1 Demo',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(apply=False, check=True))  # noqa: SLF001

    assert exit_code == 1
    assert any('SYNC_STATUS' in line for line in lines)
    assert any('RENAME' in line for line in lines)


def test_run_check_reports_status_sync_for_incomplete_archived_tasks(monkeypatch, tmp_path):
    archive_path = tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-20-demo'
    archive_path.mkdir(parents=True, exist_ok=True)
    (archive_path / 'proposal.md').write_text('# Demo\n', encoding='utf-8')
    (archive_path / '.openspec.yaml').write_text('schema: spec-driven\n', encoding='utf-8')
    (archive_path / 'tasks.md').write_text(
        '\n'.join(
            [
                '# Tasks: Demo',
                '',
                '## Status',
                '',
                '- State: archived',
                '- Progress: 1/2 completed',
                '- Last Updated: 2026-03-24',
                '',
                '## 1. Validation',
                '',
                '- [x] 1.1 Demo',
                '- [ ] 1.2 Verify cleanup',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(apply=False, check=True))  # noqa: SLF001

    assert exit_code == 1
    assert any('SYNC_STATUS' in line for line in lines)


def test_run_apply_renames_noncanonical_archive_dir(monkeypatch, tmp_path):
    archive_path = tmp_path / 'openspec' / 'changes' / 'archive' / 'e2e-demo-20260320-01'
    archive_path.mkdir(parents=True, exist_ok=True)
    (archive_path / 'proposal.md').write_text('# Demo\n', encoding='utf-8')
    (archive_path / '.openspec.yaml').write_text(
        'schema: spec-driven\ncreated: 2026-03-20\n', encoding='utf-8'
    )
    (archive_path / 'tasks.md').write_text(
        '\n'.join(
            [
                '# Tasks: Demo',
                '',
                '## Status',
                '',
                '- State: archived',
                '- Progress: 1/1 completed',
                '- Last Updated: 2026-03-24',
                '',
                '## Completed Work',
                '',
                '- [x] 1.1 Demo',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    lines = _capture_lines(monkeypatch)

    exit_code = module._run(SimpleNamespace(apply=True))  # noqa: SLF001

    assert exit_code == 0
    assert (tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-20-e2e-demo-01').is_dir()
    assert not archive_path.exists()
    assert any('RENAME' in line for line in lines)
