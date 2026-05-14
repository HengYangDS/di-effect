"""Tests for task-closeout audit CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

import pytest

import di_effect_tooling.repo.task_closeout.cli.audit_task_closeout as module
from di_effect_tooling.repo.task_closeout.audit import TaskCloseoutAuditEntry
from tests._factories import capture_run_local_prepared_command
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests._task_worktree_support import primary_status
from tests._tooling_reporting_support import capture_emit_lines
from tests._tooling_reporting_support import silence_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _entry(
    branch_name: str,
    *,
    classification: str,
    worktree_path: Optional[Path] = None,
    worktree_dirty: object = None,
    landed_in_primary: bool,
    recommended_command: Optional[str],
) -> TaskCloseoutAuditEntry:
    return TaskCloseoutAuditEntry(
        branch_name=branch_name,
        branch_head='deadbeef',
        has_active_worktree=worktree_path is not None,
        worktree_path=worktree_path.resolve() if worktree_path is not None else None,
        worktree_dirty=worktree_dirty,
        landed_in_primary=landed_in_primary,
        classification=classification,
        branch_to_primary_unique_count=1,
        primary_to_branch_unique_count=0,
        reason_codes=('demo',),
        recommended_command=recommended_command,
    )


def _result(primary_root: Path, *entries: TaskCloseoutAuditEntry) -> TestNamespace:
    return TestNamespace(
        primary_status=primary_status(primary_root, primary_root),
        entries=tuple(entries),
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_writes_json_report_and_emits_summary(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    primary.mkdir(parents=True, exist_ok=True)
    task_root = tmp_path / 'repo-task-demo'
    monkeypatch.setattr(
        module,
        'audit_task_closeout',
        lambda *args, **kwargs: _result(
            primary,
            _entry(
                'task/demo',
                classification='ready_to_close',
                worktree_path=task_root,
                worktree_dirty=False,
                landed_in_primary=False,
                recommended_command='di-effect repo task-branch closeout task/demo',
            ),
            _entry(
                'task/review',
                classification='review',
                landed_in_primary=True,
                recommended_command=None,
            ),
        ),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            output_json_path='var/reports/task-closeout.json',
            expected_primary_branch=' dev ',
            strict=False,
        ),
        current_root=primary,
    )

    report_path = primary / 'var' / 'reports' / 'task-closeout.json'
    payload = load_json_mapping_file(report_path)

    assert code == 0
    assert payload['primary_branch'] == 'dev'
    assert payload['summary'] == {
        'ready_to_close': 1,
        'ready_to_retire': 0,
        'ready_to_archive_ref': 0,
        'active_local_state': 0,
        'preserved_local_state': 0,
        'retained_worktree': 0,
        'review': 1,
        'other': 0,
    }
    assert payload['closeability'] == 'blocked'
    assert payload['entries'][0]['branch_name'] == 'task/demo'
    assert payload['entries'][0]['worktree_path'] == str(task_root.resolve())
    assert payload['entries'][0]['worktree_locked'] is False
    assert payload['entries'][0]['worktree_lock_reason'] == ''
    assert payload['entries'][1]['classification'] == 'review'
    assert messages == [
        f'Task closeout audit: closeability=blocked ready_to_close=1 ready_to_retire=0 ready_to_archive_ref=0 active_local_state=0 preserved_local_state=0 retained_worktree=0 review=1 other=0 report={report_path}'
    ]


def test_run_returns_non_zero_in_strict_mode_when_review_entries_remain(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    primary.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(
        module,
        'audit_task_closeout',
        lambda *args, **kwargs: _result(
            primary,
            _entry(
                'task/review',
                classification='review',
                landed_in_primary=False,
                recommended_command=None,
            ),
        ),
    )
    silence_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            output_json_path='task-closeout.json',
            expected_primary_branch=None,
            strict=True,
        ),
        current_root=primary,
    )

    assert code == 1


def test_run_treats_retained_worktrees_as_clear_in_strict_mode(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    primary.mkdir(parents=True, exist_ok=True)
    task_root = tmp_path / 'repo-task-demo'
    monkeypatch.setattr(
        module,
        'audit_task_closeout',
        lambda *args, **kwargs: _result(
            primary,
            _entry(
                'task/demo',
                classification='retained_worktree',
                worktree_path=task_root,
                worktree_dirty=False,
                landed_in_primary=True,
                recommended_command=None,
            ),
        ),
    )
    silence_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            output_json_path='task-closeout.json',
            expected_primary_branch=None,
            strict=True,
        ),
        current_root=primary,
    )

    payload = load_json_mapping_file(primary / 'task-closeout.json')

    assert code == 0
    assert payload['summary']['retained_worktree'] == 1
    assert payload['closeability'] == 'clear'


def test_run_strict_mode_ignores_active_local_state_entries(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    primary.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(
        module,
        'audit_task_closeout',
        lambda *args, **kwargs: _result(
            primary,
            _entry(
                'task/active',
                classification='active_local_state',
                landed_in_primary=True,
                recommended_command='di-effect repo task-branch closeout task/active',
            ),
        ),
    )
    silence_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            output_json_path='task-closeout.json',
            expected_primary_branch=None,
            strict=True,
        ),
        current_root=primary,
    )

    assert code == 0


def test_run_delegates_to_run_local_prepared_command(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}
    ctx = object()

    monkeypatch.setattr(
        module,
        'run_local_prepared_command',
        capture_run_local_prepared_command(calls, return_code=13, payload_key='locals'),
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    code = module.run(
        ctx=ctx,
        output_json_path='var/out.json',
        expected_primary_branch='dev',
        strict=True,
        config_path='config.toml',
        config_section='tools.audit',
        log_json=True,
    )

    assert code == 13
    assert calls['locals']['ctx'] is ctx
    assert calls['locals']['output_json_path'] == 'var/out.json'
    assert calls['locals']['expected_primary_branch'] == 'dev'
    assert calls['locals']['strict'] is True
    assert calls['locals']['config_path'] == 'config.toml'
    assert calls['locals']['config_section'] == 'tools.audit'
    assert calls['locals']['log_json'] is True
    assert calls['kwargs']['runner'] is module._run
    assert calls['kwargs']['runner_kwargs'] == {'current_root': tmp_path}
