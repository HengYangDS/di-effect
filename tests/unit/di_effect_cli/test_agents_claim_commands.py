"""Tests for di_effect_cli.agents claim and handoff commands."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_cli.agents.commands.claims as claims_cmd
import di_effect_cli.agents.commands.handoffs as handoffs_cmd
import di_effect_cli.agents.state.executions as executions_mod
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file

# ============================================================================
# Helpers
# ============================================================================


def _make_paths(root: Path) -> SimpleNamespace:
    base_dir = root / 'agents'
    return SimpleNamespace(
        root=root,
        checkout_root=root,
        state_root=root,
        base_dir=base_dir,
        chronicle_file=root / 'var' / 'system' / 'chronicle.jsonl',
        executions_file=base_dir / 'executions.json',
        board_file=base_dir / 'board.md',
        claims_dir=base_dir / 'claims',
        handoffs_dir=base_dir / 'handoffs',
        lock_file=base_dir / '.lock',
        git_lock_file=base_dir / 'git.lock',
    )


def _ensure_paths_layout(paths: SimpleNamespace) -> None:
    paths.base_dir.mkdir(parents=True, exist_ok=True)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    paths.handoffs_dir.mkdir(parents=True, exist_ok=True)
    paths.chronicle_file.parent.mkdir(parents=True, exist_ok=True)
    if not paths.chronicle_file.exists():
        paths.chronicle_file.write_text('', encoding='utf-8')
    if not paths.executions_file.exists():
        write_json_mapping_file(paths.executions_file, {'executions': {}}, indent=None)


def _patch_execution_runtime(monkeypatch, paths: SimpleNamespace) -> None:
    monkeypatch.setattr(executions_mod, 'get_paths', lambda: paths)
    monkeypatch.setattr(executions_mod, 'ensure_layout', lambda: _ensure_paths_layout(paths))


def _load_execution_record(paths: SimpleNamespace, task_id: str) -> dict:
    payload = load_json_mapping_file(paths.executions_file)
    for record in payload.get('executions', {}).values():
        if record.get('task_id') == task_id:
            return dict(record)
    message = 'Missing execution record for {0}'.format(task_id)
    raise AssertionError(message)


# ============================================================================
# Tests
# ============================================================================


def test_claim_commands(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    _ensure_paths_layout(paths)
    _patch_execution_runtime(monkeypatch, paths)
    recorded = []
    monkeypatch.setattr(claims_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(claims_cmd, 'ensure_layout', lambda: _ensure_paths_layout(paths))
    monkeypatch.setattr(claims_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(claims_cmd, 'append_event', recorded.append)
    monkeypatch.setattr(claims_cmd, 'load_events', list)
    monkeypatch.setattr(claims_cmd, 'load_claims', dict)
    monkeypatch.setattr(
        claims_cmd,
        'build_state',
        lambda events: ({'task-1': {'task_branch': 'task/task-1', 'depends_on_task_ids': []}}, []),
    )
    monkeypatch.setattr(
        claims_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            current_root=paths.root,
            current_branch='task/task-1',
            current_checkout_kind='linked',
            primary_root=paths.root,
            primary_expected_branch='dev',
            primary_matches_expected=True,
            task_branch='task/task-1',
            expected_task_worktree_path=paths.root,
        ),
    )

    claim_path = paths.claims_dir / 'task-1.lock'
    write_json_mapping_file(
        claim_path,
        {'task_id': 'task-1', 'agent': 'agent-x', 'ttl_minutes': 1},
        indent=None,
    )
    assert claims_cmd.claim_task('task-1', 'agent-1', 1, False) == 1

    claim_path.unlink()
    assert claims_cmd.claim_task('task-1', 'agent-1', 1, False) == 0
    claim = load_json_mapping_file(claim_path)
    assert claim['execution_id']
    assert claim['execution_disposition'] == 'active'
    execution = _load_execution_record(paths, 'task-1')
    assert execution['execution_id'] == claim['execution_id']
    assert execution['disposition'] == 'active'
    assert execution['transition_capsule']['subject_kind'] == 'task'
    assert execution['transition_capsule']['subject_id'] == 'task-1'
    assert execution['transition_capsule']['execution_disposition'] == 'active'
    assert recorded[-1]['type'] == 'claim'
    assert recorded[-1]['transition_capsule']['subject_kind'] == 'task'
    assert recorded[-1]['transition_capsule']['subject_id'] == 'task-1'
    assert recorded[-1]['transition_capsule']['execution_disposition'] == 'active'

    assert claims_cmd.release_task('task-1', 'agent-1', 'done') == 0
    execution = _load_execution_record(paths, 'task-1')
    assert execution['disposition'] == 'sealed'
    assert execution['transition_capsule']['execution_disposition'] == 'sealed'
    assert recorded[-1]['type'] == 'release'
    assert recorded[-1]['transition_capsule']['subject_kind'] == 'task'
    assert recorded[-1]['transition_capsule']['subject_id'] == 'task-1'
    assert recorded[-1]['transition_capsule']['execution_disposition'] == 'sealed'

    monkeypatch.setattr(claims_cmd, 'task_exists', lambda _task: True)
    monkeypatch.setattr(claims_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(claims_cmd, 'git_status_files', lambda: ['a.py'])
    args = SimpleNamespace(
        task_id='task-1', ttl_minutes=5, force=False, agent='agent-1', sync_files=True
    )
    assert claims_cmd.run_claim(args) == 0

    args = SimpleNamespace(task_id='task-1', status='next', agent='agent-1')
    assert claims_cmd.run_release(args) == 0

    args = SimpleNamespace(
        task_id=None,
        message='note',
        agent='agent-1',
        kind='context',
        related_task=['task-2'],
        ref=['docs/spec.md'],
    )
    assert claims_cmd.run_note(args) == 0


def test_task_handoff_command(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    _ensure_paths_layout(paths)
    _patch_execution_runtime(monkeypatch, paths)
    recorded = []
    monkeypatch.setattr(handoffs_cmd, 'ensure_layout', lambda: _ensure_paths_layout(paths))
    monkeypatch.setattr(
        handoffs_cmd,
        'handoff_markdown_path',
        lambda task_id: paths.handoffs_dir / '{0}.md'.format(task_id),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'handoff_json_path',
        lambda task_id: paths.handoffs_dir / '{0}.json'.format(task_id),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'path_ref',
        lambda path: path.relative_to(paths.root).as_posix(),
    )
    monkeypatch.setattr(handoffs_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(handoffs_cmd, 'append_event', recorded.append)
    monkeypatch.setattr(handoffs_cmd, 'load_events', list)
    monkeypatch.setattr(
        handoffs_cmd,
        'build_state',
        lambda events: (
            {
                'task-1': {
                    'id': 'task-1',
                    'title': 'Task 1',
                    'status': 'now',
                    'scope': 'core',
                    'task_branch': 'task/task-1',
                }
            },
            [],
        ),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'load_claims',
        lambda: {
            'task-1': {
                'task_id': 'task-1',
                'agent': 'agent-1',
                'task_branch': 'task/task-1',
                'checkout_root': paths.root.as_posix(),
                'checkout_branch': 'task/task-1',
                'checkout_kind': 'linked',
                'primary_root': (paths.root.parent / 'primary').as_posix(),
                'primary_expected_branch': 'dev',
                'expected_checkout_root': (paths.root.parent / 'task-task-1').as_posix(),
            }
        },
    )
    monkeypatch.setattr(handoffs_cmd, 'get_agent_id', lambda args: args.agent)

    args = SimpleNamespace(
        task_id='task-1',
        last_step='Implemented branch binding.',
        next_action='Run targeted gates.',
        blocker=['None'],
        evidence_ref=['var/evidence/demo/report.txt'],
        spec_ref=['openspec/changes/enforce-primary-worktree-dev/proposal.md'],
        rollback_hint='Re-claim the task before resuming.',
        force=False,
        quiet=True,
        agent='agent-1',
    )
    assert handoffs_cmd.run_task_handoff(args) == 0
    assert (paths.handoffs_dir / 'task-1.md').is_file()
    assert (paths.handoffs_dir / 'task-1.json').is_file()
    assert recorded
    assert recorded[0]['type'] == 'task.handoff'
    assert recorded[0]['execution_id']
    assert recorded[0]['execution_disposition'] == 'handoff'
    assert 'handoff_next_action' not in recorded[0]
    assert 'handoff_updated' not in recorded[0]
    assert recorded[0]['transition_capsule']['subject_kind'] == 'task'
    assert recorded[0]['transition_capsule']['subject_id'] == 'task-1'
    payload = load_json_mapping_file(paths.handoffs_dir / 'task-1.json')
    assert payload['execution_id'] == recorded[0]['execution_id']
    assert payload['primary_expected_branch'] == 'dev'
    assert payload['transition_capsule']['subject_kind'] == 'task'
    assert payload['transition_capsule']['subject_id'] == 'task-1'
    assert payload['transition_capsule']['execution_id'] == recorded[0]['execution_id']
    assert payload['transition_capsule']['recovery_commands'] == ['Run targeted gates.']
    execution = _load_execution_record(paths, 'task-1')
    assert execution['execution_id'] == recorded[0]['execution_id']
    assert execution['disposition'] == 'handoff'
    assert execution['handoff_json_ref'] == 'agents/handoffs/task-1.json'
    assert execution['transition_capsule']['subject_kind'] == 'task'
    assert execution['transition_capsule']['subject_id'] == 'task-1'
    assert execution['transition_capsule']['execution_id'] == recorded[0]['execution_id']
    assert execution['transition_capsule']['next_action'] == 'Run targeted gates.'


def test_claim_sync_no_git_status_files_human(monkeypatch, capsys):
    monkeypatch.setattr(claims_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(claims_cmd, 'task_exists', lambda _task: True)
    monkeypatch.setattr(claims_cmd, 'claim_task', lambda *args, **kwargs: 0)
    monkeypatch.setattr(claims_cmd, 'git_status_files', list)

    args = SimpleNamespace(
        task_id='task-1',
        ttl_minutes=5,
        force=False,
        agent='agent-1',
        sync_files=True,
        bootstrap_worktree=False,
    )
    assert claims_cmd.run_claim(args) == 0
    out = capsys.readouterr().out
    assert 'Claim Sync' in out
    assert 'task-1' in out
    assert 'No git status files found for sync.' in out


def test_run_claim_bootstraps_primary_checkout(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    linked = tmp_path / 'di-effect-task-task-1'
    monkeypatch.setattr(claims_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(claims_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(claims_cmd, 'load_events', list)
    monkeypatch.setattr(
        claims_cmd,
        'build_state',
        lambda events: ({'task-1': {'task_branch': 'task/task-1', 'depends_on_task_ids': []}}, []),
    )
    monkeypatch.setattr(
        claims_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            current_root=paths.root,
            current_branch='dev',
            current_checkout_kind='primary',
            primary_root=paths.root,
            primary_expected_branch='dev',
            primary_matches_expected=True,
            task_branch='task/task-1',
            expected_task_worktree_path=linked,
        ),
    )
    monkeypatch.setattr(
        claims_cmd,
        'ensure_task_worktree',
        lambda *args, **kwargs: SimpleNamespace(worktree_path=linked, task_branch='task/task-1'),
    )
    commands = []

    def _fake_run_command(command, **kwargs):  # noqa: ANN001
        commands.append((list(command), kwargs))
        return SimpleNamespace(returncode=0, stdout='', stderr='')

    monkeypatch.setattr(claims_cmd, 'run_command', _fake_run_command)

    args = SimpleNamespace(
        task_id='task-1',
        ttl_minutes=5,
        force=False,
        agent='agent-1',
        sync_files=False,
        bootstrap_worktree=True,
    )

    assert claims_cmd.run_claim(args) == 0
    assert commands[0][0][:4] == [
        claims_cmd.sys.executable,
        '-m',
        'di_effect_cli.agents.cli',
        'claim',
    ]
    assert commands[0][0][4:] == ['task-1', '--ttl-min', '5']
    assert commands[0][1]['cwd'] == linked


def test_claim_task_rejects_primary_checkout(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(claims_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(claims_cmd, 'ensure_layout', lambda: None)
    monkeypatch.setattr(claims_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(claims_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(claims_cmd, 'load_events', list)
    monkeypatch.setattr(claims_cmd, 'load_claims', dict)
    monkeypatch.setattr(
        claims_cmd,
        'build_state',
        lambda events: ({'task-1': {'task_branch': 'task/task-1', 'depends_on_task_ids': []}}, []),
    )
    monkeypatch.setattr(
        claims_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            current_root=paths.root,
            current_branch='dev',
            current_checkout_kind='primary',
            primary_root=paths.root,
            primary_expected_branch='dev',
            primary_matches_expected=True,
            task_branch='task/task-1',
            expected_task_worktree_path=paths.root / 'linked-task-1',
        ),
    )

    assert claims_cmd.claim_task('task-1', 'agent-1', 5, False) != 0


def test_claim_task_rejects_active_unshared_overlap(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    foreign_root = tmp_path / 'foreign'
    monkeypatch.setattr(claims_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(claims_cmd, 'ensure_layout', lambda: None)
    monkeypatch.setattr(claims_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(claims_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(claims_cmd, 'load_events', list)
    monkeypatch.setattr(
        claims_cmd,
        'load_claims',
        lambda: {
            'task-2': {
                'task_id': 'task-2',
                'agent': 'agent-2',
                'stale': False,
                'checkout_root': foreign_root.as_posix(),
            }
        },
    )
    monkeypatch.setattr(
        claims_cmd,
        'build_state',
        lambda events: (
            {
                'task-1': {
                    'task_branch': 'task/task-1',
                    'depends_on_task_ids': [],
                    'status': 'next',
                    'files': ['conflict.py'],
                    'shared_files': [],
                    'shared_file_owner_task_id': '',
                },
                'task-2': {
                    'task_branch': 'task/task-2',
                    'depends_on_task_ids': [],
                    'status': 'now',
                    'files': ['conflict.py'],
                    'shared_files': [],
                    'shared_file_owner_task_id': '',
                },
            },
            [],
        ),
    )
    monkeypatch.setattr(
        claims_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            current_root=paths.root,
            current_branch='task/task-1',
            current_checkout_kind='linked',
            primary_root=paths.root,
            primary_expected_branch='dev',
            primary_matches_expected=True,
            task_branch='task/task-1',
            expected_task_worktree_path=paths.root,
        ),
    )

    assert claims_cmd.claim_task('task-1', 'agent-1', 5, False) != 0


def test_claim_task_rejects_active_checkout_reuse(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(claims_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(claims_cmd, 'ensure_layout', lambda: None)
    monkeypatch.setattr(claims_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(claims_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(claims_cmd, 'load_events', list)
    monkeypatch.setattr(
        claims_cmd,
        'load_claims',
        lambda: {
            'task-2': {
                'task_id': 'task-2',
                'agent': 'agent-2',
                'stale': False,
                'checkout_root': paths.root.as_posix(),
            }
        },
    )
    monkeypatch.setattr(
        claims_cmd,
        'build_state',
        lambda events: ({'task-1': {'task_branch': 'task/task-1', 'depends_on_task_ids': []}}, []),
    )
    monkeypatch.setattr(
        claims_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            current_root=paths.root,
            current_branch='task/task-1',
            current_checkout_kind='linked',
            primary_root=paths.root,
            primary_expected_branch='dev',
            primary_matches_expected=True,
            task_branch='task/task-1',
            expected_task_worktree_path=paths.root,
        ),
    )

    assert claims_cmd.claim_task('task-1', 'agent-1', 5, False) != 0


def test_claim_task_allows_active_shared_owned_overlap(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    _ensure_paths_layout(paths)
    _patch_execution_runtime(monkeypatch, paths)
    foreign_root = tmp_path / 'foreign'
    monkeypatch.setattr(claims_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(claims_cmd, 'ensure_layout', lambda: _ensure_paths_layout(paths))
    monkeypatch.setattr(claims_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(claims_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(claims_cmd, 'load_events', list)
    monkeypatch.setattr(
        claims_cmd,
        'load_claims',
        lambda: {
            'task-2': {
                'task_id': 'task-2',
                'agent': 'agent-2',
                'stale': False,
                'checkout_root': foreign_root.as_posix(),
            }
        },
    )
    monkeypatch.setattr(
        claims_cmd,
        'build_state',
        lambda events: (
            {
                'task-1': {
                    'task_branch': 'task/task-1',
                    'depends_on_task_ids': [],
                    'status': 'next',
                    'files': ['shared.py'],
                    'shared_files': ['shared.py'],
                    'shared_file_owner_task_id': 'task-1',
                },
                'task-2': {
                    'task_branch': 'task/task-2',
                    'depends_on_task_ids': [],
                    'status': 'now',
                    'files': ['shared.py'],
                    'shared_files': ['shared.py'],
                    'shared_file_owner_task_id': 'task-1',
                },
            },
            [],
        ),
    )
    monkeypatch.setattr(
        claims_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            current_root=paths.root,
            current_branch='task/task-1',
            current_checkout_kind='linked',
            primary_root=paths.root,
            primary_expected_branch='dev',
            primary_matches_expected=True,
            task_branch='task/task-1',
            expected_task_worktree_path=paths.root,
        ),
    )

    assert claims_cmd.claim_task('task-1', 'agent-1', 5, False) == 0
    execution = _load_execution_record(paths, 'task-1')
    assert execution['disposition'] == 'active'
