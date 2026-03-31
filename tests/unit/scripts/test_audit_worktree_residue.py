"""Tests for scripts.maintenance.audit_worktree_residue."""

# ============================================================================
# Imports
# ============================================================================

import os
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from types import SimpleNamespace

from scripts.maintenance import audit_worktree_residue as audit

# ============================================================================
# Tests
# ============================================================================


def test_parse_worktree_list_extracts_branch_names():
    rows = audit._parse_worktree_list(  # noqa: SLF001
        '\n'.join(
            [
                'worktree C:/repo/di-effect',
                'HEAD 1234',
                'branch refs/heads/dev',
                '',
                'worktree C:/repo/di-effect-task-demo',
                'HEAD 5678',
                'branch refs/heads/task/demo',
                '',
            ]
        )
    )
    assert rows[0]['branch'] == 'dev'
    assert rows[1]['branch'] == 'task/demo'


def test_resolve_repo_family_name_prefers_primary_dev_checkout(tmp_path):
    current = tmp_path / 'di-effect-task-demo'
    current.mkdir()
    primary = tmp_path / 'di-effect'
    primary.mkdir()

    family = audit._resolve_repo_family_name(  # noqa: SLF001
        root=current,
        worktrees=[
            {'display_path': str(current), 'branch': 'task/demo'},
            {'display_path': str(primary), 'branch': 'dev'},
        ],
    )
    assert family == 'di-effect'


def test_audit_projects_root_marks_registered_worktree_protected(tmp_path):
    root = tmp_path / 'di-effect'
    root.mkdir()
    task = tmp_path / 'di-effect-task-demo'
    task.mkdir()

    rows = audit._audit_projects_root(  # noqa: SLF001
        projects_root=tmp_path,
        repo_name='di-effect',
        worktrees=[
            {'path': audit._normalize_path(str(root)), 'branch': 'dev'},  # noqa: SLF001
            {'path': audit._normalize_path(str(task)), 'branch': 'task/demo'},  # noqa: SLF001
        ],
    )
    protected = {row['name']: row for row in rows}
    assert protected['di-effect']['classification'] == 'protected'
    assert protected['di-effect-task-demo']['classification'] == 'protected'
    assert protected['di-effect-task-demo']['branch'] == 'task/demo'


def test_audit_projects_root_marks_unregistered_git_checkout_review(tmp_path):
    root = tmp_path / 'di-effect'
    root.mkdir()
    stray = tmp_path / 'di-effect-stray'
    stray.mkdir()
    (stray / '.git').write_text('gitdir: nowhere\n', encoding='utf-8')

    rows = audit._audit_projects_root(  # noqa: SLF001
        projects_root=tmp_path,
        repo_name='di-effect',
        worktrees=[{'path': audit._normalize_path(str(root)), 'branch': 'dev'}],  # noqa: SLF001
    )
    row = next(item for item in rows if item['name'] == 'di-effect-stray')
    assert row['classification'] == 'review'
    assert 'unregistered_git_checkout' in row['reason_codes']


def test_classify_temp_candidate_marks_empty_directory_safe(tmp_path):
    now = datetime(2026, 3, 31, 1, 0, tzinfo=timezone.utc)
    candidate = tmp_path / 'di-effect-pytest'
    candidate.mkdir()

    row = audit._classify_temp_candidate(  # noqa: SLF001
        path=candidate,
        scope='temp_root',
        stale_age_hours=24,
        process_commands=[],
        now=now,
    )
    assert row['classification'] == 'safe_to_delete'
    assert 'empty_temp_directory' in row['reason_codes']


def test_classify_temp_candidate_marks_stale_directory_safe_when_unreferenced(tmp_path):
    now = datetime(2026, 3, 31, 12, 0, tzinfo=timezone.utc)
    candidate = tmp_path / 'di-effect-residual-openspec-shells'
    candidate.mkdir()
    payload = candidate / 'report.txt'
    payload.write_text('old residue\n', encoding='utf-8')
    old_ts = (now - timedelta(hours=72)).timestamp()
    os.utime(str(payload), (old_ts, old_ts))
    os.utime(str(candidate), (old_ts, old_ts))

    row = audit._classify_temp_candidate(  # noqa: SLF001
        path=candidate,
        scope='temp_root',
        stale_age_hours=24,
        process_commands=[],
        now=now,
    )
    assert row['classification'] == 'safe_to_delete'
    assert row['is_stale'] is True
    assert 'stale_temp_directory' in row['reason_codes']
    assert 'no_process_reference' in row['reason_codes']


def test_classify_temp_candidate_keeps_process_referenced_directory_in_review(tmp_path):
    now = datetime(2026, 3, 31, 12, 0, tzinfo=timezone.utc)
    candidate = tmp_path / 'di-effect-live-output'
    candidate.mkdir()
    payload = candidate / 'report.txt'
    payload.write_text('active output\n', encoding='utf-8')
    old_ts = (now - timedelta(hours=72)).timestamp()
    os.utime(str(payload), (old_ts, old_ts))
    os.utime(str(candidate), (old_ts, old_ts))

    row = audit._classify_temp_candidate(  # noqa: SLF001
        path=candidate,
        scope='temp_root',
        stale_age_hours=24,
        process_commands=[str(candidate)],
        now=now,
    )
    assert row['classification'] == 'review'
    assert 'process_reference_detected' in row['reason_codes']


def test_run_strict_fails_when_review_candidates(monkeypatch, tmp_path):
    monkeypatch.setattr(audit, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        audit,
        '_collect_registered_worktrees',
        lambda _root: [{'path': audit._normalize_path(str(tmp_path)), 'branch': 'dev'}],  # noqa: SLF001
    )
    monkeypatch.setattr(
        audit,
        '_audit_projects_root',
        lambda **_kwargs: [
            {
                'path': 'C:/tmp/di-effect-stray',
                'name': 'di-effect-stray',
                'scope': 'projects_sibling',
                'classification': 'review',
                'reason_codes': ['unregistered_git_checkout'],
                'has_git': True,
                'entry_count': 1,
                'bytes': 0,
                'latest_mtime': '2026-03-31T00:00:00Z',
            }
        ],
    )
    monkeypatch.setattr(audit, '_audit_temp_root', lambda **_kwargs: [])
    monkeypatch.setattr(audit, '_list_process_command_lines', list)

    args = SimpleNamespace(
        projects_root=None,
        temp_root=None,
        stale_age_hours=24,
        include_copilot_caches=True,
        output_json_path='var/artifacts/coordination/worktree_residue_audit.json',
        strict=True,
    )
    code = audit._run(args)  # noqa: SLF001
    assert code == 1
    assert (
        tmp_path / 'var' / 'artifacts' / 'coordination' / 'worktree_residue_audit.json'
    ).exists()
