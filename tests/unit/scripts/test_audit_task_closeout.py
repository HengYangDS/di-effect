"""Tests for scripts.git.audit_task_closeout."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_tooling.repo.task_closeout import TaskCloseoutAuditEntry
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo
from scripts.git import audit_task_closeout as module
from tests._json import load_json_mapping_file

# ============================================================================
# Helpers
# ============================================================================


def _status(primary_root: Path) -> PrimaryWorktreeStatus:
    return PrimaryWorktreeStatus(
        current_root=primary_root,
        expected_branch='dev',
        primary_worktree=WorktreeInfo(
            path=primary_root,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=WorktreeInfo(
            path=primary_root,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        primary_is_current=True,
        primary_is_dirty=False,
        primary_matches_expected=True,
    )


def _entry(
    branch_name: str,
    *,
    classification: str,
    worktree_path: Optional[Path] = None,
    worktree_dirty=None,
    landed_in_primary: bool,
    recommended_command: str,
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


def _result(primary_root: Path, *entries: TaskCloseoutAuditEntry) -> SimpleNamespace:
    return SimpleNamespace(
        primary_status=_status(primary_root),
        entries=tuple(entries),
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_writes_json_report_and_emits_summary(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    primary.mkdir(parents=True, exist_ok=True)
    task_root = tmp_path / 'repo-task-demo'
    messages = []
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
                recommended_command='python -m scripts.git.closeout_task_branch task/demo',
            ),
            _entry(
                'task/review',
                classification='review',
                landed_in_primary=True,
                recommended_command=None,
            ),
        ),
    )
    monkeypatch.setattr(
        module,
        'resolve_repo_path',
        lambda root, raw_path: (Path(root) / str(raw_path)).resolve(),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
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
        'review': 1,
    }
    assert payload['entries'][0]['branch_name'] == 'task/demo'
    assert payload['entries'][0]['worktree_path'] == str(task_root.resolve())
    assert payload['entries'][1]['classification'] == 'review'
    assert messages == [
        'Task closeout audit: ready_to_close=1 ready_to_retire=0 ready_to_archive_ref=0 review=1 report={0}'.format(
            report_path
        )
    ]


def test_run_returns_non_zero_in_strict_mode_when_review_entries_remain(
    monkeypatch,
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
    monkeypatch.setattr(
        module,
        'resolve_repo_path',
        lambda root, raw_path: (Path(root) / str(raw_path)).resolve(),
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            output_json_path='task-closeout.json',
            expected_primary_branch=None,
            strict=True,
        ),
        current_root=primary,
    )

    assert code == 1


<<<<<<< HEAD

||||||| cdf0a5b61
def test_run_applies_cli_options_before_dispatch(monkeypatch, tmp_path: Path) -> None:
=======
>>>>>>> dev
def test_run_prepares_cli_args_before_dispatch(monkeypatch, tmp_path: Path) -> None:
    calls = {}
    ctx = object()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['cli_kwargs'] = kwargs
        return SimpleNamespace(
            output_json_path=kwargs['output_json_path'],
            expected_primary_branch=kwargs['expected_primary_branch'],
            strict=kwargs['strict'],
        )

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_run(args, *, current_root):
        calls['run'] = (args, current_root)
        return 13

    monkeypatch.setattr(module, '_run', _fake_run)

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
    assert calls['ctx'] is ctx
    assert calls['run'][0].output_json_path == 'var/out.json'
    assert calls['run'][0].expected_primary_branch == 'dev'
    assert calls['run'][0].strict is True
    assert calls['cli_kwargs']['config_path'] == 'config.toml'
    assert calls['cli_kwargs']['config_section'] == 'tools.audit'
    assert calls['cli_kwargs']['log_json'] is True
    assert calls['cli_kwargs']['script_path'] == Path(module.__file__)
    assert calls['run'][1] == tmp_path

def test_main_delegates_to_run_app(monkeypatch) -> None:
    monkeypatch.setattr(module, 'run_app', lambda app: 9)

    assert module.main() == 9
