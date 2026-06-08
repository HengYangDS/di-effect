"""Tests for task-closeout CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_closeout.cli.closeout_task_branch as module
from di_effect_tooling.repo.task_branch.archive import ArchivedTaskBranchRef
from di_effect_tooling.repo.task_branch.archive import TaskBranchRefArchiveBatchResult
from di_effect_tooling.repo.task_branch.integration.workflow import TaskBranchIntegrationResult
from di_effect_tooling.repo.task_closeout.closeout import TaskBranchCloseoutResult
from di_effect_tooling.repo.task_closeout.closeout import TaskCloseoutDecisionSummary
from di_effect_tooling.repo.task_worktree.handoff.scope import DirtyWorktreeScope
from di_effect_tooling.repo.task_worktree.retirement import TaskWorktreeRetirementResult
from tests._namespace import TestNamespace
from tests._task_worktree_fixtures import primary_status
from tests._tooling_output_capture import capture_emit_lines
from tests._tooling_output_capture import silence_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _archive_batch(
    primary_root: Path,
    archive_root: Path,
    *,
    deleted: bool,
) -> TaskBranchRefArchiveBatchResult:
    return TaskBranchRefArchiveBatchResult(
        primary_status=primary_status(primary_root, primary_root),
        archive_root=archive_root.resolve(),
        archived_refs=(
            ArchivedTaskBranchRef(
                branch_name='task/demo',
                branch_head='deadbeef',
                archive_dir=(archive_root / 'task-demo').resolve(),
                bundle_path=(archive_root / 'task-demo' / 'task-demo.bundle').resolve(),
                remote_refs_at_head=(),
                branch_to_primary_unique_count=1,
                primary_to_branch_unique_count=0,
                deleted=deleted,
            ),
        ),
    )


def _integration_result(primary_root: Path, integration_root: Path) -> TaskBranchIntegrationResult:
    return TaskBranchIntegrationResult(
        source_branch='task/demo',
        integration_branch='dev',
        integration_worktree_branch='integration/dev',
        integration_worktree_path=integration_root.resolve(),
        replayed_commits=('c1', 'c2'),
        promoted_release_branch='master',
        pushed_refs=(),
        primary_status=primary_status(primary_root, primary_root),
    )


def _decision_summary() -> TaskCloseoutDecisionSummary:
    return TaskCloseoutDecisionSummary(
        base_ref='base',
        head_ref='HEAD',
        changed_paths=(
            'docs/decisions/dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md',
            'docs/decisions/dec/dec-code-links.md',
            'docs/_generated/decision-graph.md',
        ),
        primary_record_paths=(
            'docs/decisions/dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md',
        ),
        generated_artifact_paths=('docs/_generated/decision-graph.md',),
        implementation_link_paths=('docs/decisions/dec/dec-code-links.md',),
        governance_doc_paths=(),
        metadata_paths=(),
        ledger_events=(
            'DEC-009 1.4 2026-05-14 Mechanized: Mechanize stale-lease takeover evidence',
        ),
        risk_labels=(
            'primary-record-change',
            'decision-ledger-change',
            'implementation-link-change',
            'generated-artifact-change',
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_integration_and_retirement_summary(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    integration_root = tmp_path / 'repo-integration-dev'
    task_root = tmp_path / 'repo-task-demo'
    archive_root = tmp_path / 'archive'
    monkeypatch.setattr(
        module,
        'closeout_task_branch',
        lambda *args, **kwargs: TaskBranchCloseoutResult(
            branch_name='task/demo',
            integration_result=_integration_result(primary, integration_root),
            retirement_result=TaskWorktreeRetirementResult(
                branch_name='task/demo',
                worktree_path=task_root.resolve(),
                archive_result=_archive_batch(primary, archive_root, deleted=True),
            ),
            archive_result=None,
            primary_status=primary_status(primary, primary),
            decision_summary=_decision_summary(),
        ),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            source_branch='demo',
            path=None,
            archive_root=None,
            expected_primary_branch=None,
            promote_master=True,
            delete=True,
        ),
        current_root=primary,
    )

    assert code == 0
    assert messages[0] == 'Closed out task branch: task/demo'
    assert any('Integrated via ' in message for message in messages)
    assert any('replayed 2 commit(s).' in message for message in messages)
    assert any('Promoted release branch: master' in message for message in messages)
    assert any('Removed worktree:' in message for message in messages)
    assert any('Archive root:' in message for message in messages)
    assert any('Archived task refs: 1' in message for message in messages)
    assert any('Deleted local refs: task/demo' in message for message in messages)
    assert any('Primary checkout remains on dev' in message for message in messages)
    assert any(
        'Decision closeout summary: primary_records=1 generated_artifacts=1 '
        'implementation_links=1 governance_docs=0 metadata=0 ledger_events=1' in message
        for message in messages
    )
    assert any('Decision ledger events: DEC-009 1.4 2026-05-14' in message for message in messages)


def test_run_emits_ref_only_summary_when_no_task_worktree_exists(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    archive_root = tmp_path / 'archive'
    monkeypatch.setattr(
        module,
        'closeout_task_branch',
        lambda *args, **kwargs: TaskBranchCloseoutResult(
            branch_name='task/demo',
            integration_result=None,
            retirement_result=None,
            archive_result=_archive_batch(primary, archive_root, deleted=False),
            primary_status=primary_status(primary, primary),
        ),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            source_branch='demo',
            path=None,
            archive_root=None,
            expected_primary_branch=None,
            promote_master=False,
            delete=False,
        ),
        current_root=primary,
    )

    assert code == 0
    assert any(
        'Integration step: skipped; task branch already landed in dev.' in message
        for message in messages
    )
    assert any(
        'Ref-only closeout: no active task worktree was present.' in message for message in messages
    )
    assert any('Archive root:' in message for message in messages)
    assert any('Archived task refs: 1' in message for message in messages)
    assert not any('Deleted local refs:' in message for message in messages)


def test_run_emits_preserved_local_state_summary(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    source_root = tmp_path / 'repo-task-demo'
    preserved_root = tmp_path / 'repo-task-demo-handoff'
    archive_root = tmp_path / 'archive'
    monkeypatch.setattr(
        module,
        'closeout_task_branch',
        lambda *args, **kwargs: TaskBranchCloseoutResult(
            branch_name='task/demo',
            integration_result=None,
            retirement_result=TaskWorktreeRetirementResult(
                branch_name='task/demo',
                worktree_path=source_root.resolve(),
                archive_result=_archive_batch(primary, archive_root, deleted=True),
            ),
            archive_result=None,
            primary_status=primary_status(primary, primary),
            preserved_branch='task/demo-handoff-20260415-120000',
            preserved_worktree_path=preserved_root.resolve(),
            scope=DirtyWorktreeScope(
                staged_patch='',
                unstaged_patch='diff',
                tracked_paths=('README.md',),
                untracked_paths=('notes.txt',),
            ),
        ),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            source_branch='demo',
            path=None,
            archive_root=None,
            expected_primary_branch=None,
            promote_master=False,
            delete=True,
        ),
        current_root=primary,
    )

    assert code == 0
    assert any(
        'Preserved local state branch: task/demo-handoff-20260415-120000' in message
        for message in messages
    )
    assert any(f'Preserved worktree: {preserved_root.resolve()}' in message for message in messages)
    assert any(
        'Transferred scope: 1 tracked path(s), 1 untracked path(s).' in message
        for message in messages
    )


def test_run_reports_failure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    monkeypatch.setattr(
        module,
        'closeout_task_branch',
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('closeout failed')),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            source_branch='demo',
            path=None,
            archive_root=None,
            expected_primary_branch=None,
            promote_master=False,
            delete=False,
        ),
        current_root=primary,
    )

    assert code == 2
    assert messages == ['closeout failed']


def test_run_resolves_relative_paths_and_expected_branch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    calls = {}

    def _fake_closeout_task_branch(*args: object, **kwargs: object) -> object:
        calls['args'] = args
        calls['kwargs'] = kwargs
        return TaskBranchCloseoutResult(
            branch_name='task/demo',
            integration_result=None,
            retirement_result=None,
            archive_result=_archive_batch(primary, tmp_path / 'archive', deleted=False),
            primary_status=primary_status(primary, primary),
        )

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(module, 'closeout_task_branch', _fake_closeout_task_branch)
    silence_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            source_branch='demo',
            path='repo-integration-dev',
            archive_root='archive-root',
            expected_primary_branch=' dev ',
            promote_master=True,
            delete=True,
        ),
        current_root=primary,
    )

    assert code == 0
    assert calls['args'] == (primary,)
    assert calls['kwargs']['target_path'] == (tmp_path / 'repo-integration-dev').resolve()
    assert calls['kwargs']['archive_root'] == (tmp_path / 'archive-root').resolve()
    assert calls['kwargs']['expected_primary_branch'] == 'dev'
    assert calls['kwargs']['promote_release'] is True
    assert calls['kwargs']['delete'] is True


def test_run_prepares_cli_args_before_dispatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}
    ctx = object()

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:
        calls['ctx'] = ctx_value
        calls['cli_kwargs'] = kwargs
        return TestNamespace(
            source_branch=kwargs['source_branch'],
            path=kwargs['path'],
            archive_root=kwargs['archive_root'],
            expected_primary_branch=kwargs['expected_primary_branch'],
            promote_master=kwargs['promote_master'],
            delete=kwargs['delete'],
        )

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_run(args: object, *, current_root: object) -> int:
        calls['run'] = (args, current_root)
        return 19

    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        source_branch='demo',
        path='integration-root',
        archive_root='archive-root',
        expected_primary_branch='dev',
        promote_master=True,
        delete=True,
        config_path='config.toml',
        config_section='tools.closeout',
        log_json=True,
    )

    assert code == 19
    assert calls['ctx'] is ctx
    assert calls['run'][0].source_branch == 'demo'
    assert calls['run'][0].path == 'integration-root'
    assert calls['run'][0].archive_root == 'archive-root'
    assert calls['run'][0].expected_primary_branch == 'dev'
    assert calls['run'][0].promote_master is True
    assert calls['run'][0].delete is True
    assert calls['cli_kwargs']['config_path'] == 'config.toml'
    assert calls['cli_kwargs']['config_section'] == 'tools.closeout'
    assert calls['cli_kwargs']['log_json'] is True
    assert calls['cli_kwargs']['script_path'] == Path(module.__file__).resolve()
    assert calls['run'][1] == tmp_path
