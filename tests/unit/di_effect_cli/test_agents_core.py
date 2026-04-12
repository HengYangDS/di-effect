"""Tests for di_effect_cli.agents core helpers."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from types import SimpleNamespace

import di_effect_cli.agents.commands.commit.coordination as commit_coordination_mod
import di_effect_cli.agents.core.config as config_mod
import di_effect_cli.agents.core.identity as identity_mod
import di_effect_cli.agents.core.time as time_mod
import di_effect_cli.agents.git.branches as git_branches_mod
import di_effect_cli.agents.git.diff as git_diff_mod
import di_effect_cli.agents.git.status as git_status_mod
import di_effect_cli.agents.io.files as files_mod
import di_effect_cli.agents.io.json as json_mod
import di_effect_cli.agents.io.lock as lock_mod
import di_effect_cli.agents.io.output as output_mod
import di_effect_cli.agents.io.paths as paths_mod
import di_effect_cli.agents.state.board as board_mod
import di_effect_cli.agents.state.claims as claims_mod
import di_effect_cli.agents.state.coordination as coordination_mod
import di_effect_cli.agents.state.events as events_mod
import di_effect_cli.agents.state.execution_mode as execution_mode_mod
import di_effect_cli.agents.state.presence as presence_mod
import di_effect_cli.agents.state.projection as projection_mod
import di_effect_cli.agents.state.score as score_mod
import di_effect_cli.agents.state.tasks as state_mod
from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.config.loaders.files import write_toml_mapping
from tests._json import load_json_mapping_file
from tests._json import parse_json_mapping_text
from tests._json import write_json_document_file
from tests._json import write_jsonl_documents_file
from tests._toml import write_toml_mapping_file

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
        board_file=base_dir / 'board.md',
        claims_dir=base_dir / 'claims',
        handoffs_dir=base_dir / 'handoffs',
        lock_file=base_dir / '.lock',
        git_lock_file=base_dir / 'git.lock',
    )


def _make_repo_checkout(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / '.git').write_text('gitdir: worktrees/test\n', encoding='utf-8')
    write_toml_mapping(root / 'pyproject.toml', {'project': {'name': 'di-effect'}})
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    (root / '.config' / 'tooling' / 'agents').mkdir(parents=True, exist_ok=True)
    return root


# ============================================================================
# Tests
# ============================================================================


def test_identity_json_output_and_time(monkeypatch, tmp_path, capsys):
    args = SimpleNamespace(agent='agent-1')
    assert identity_mod.get_agent_id(args) == 'agent-1'
    monkeypatch.setenv('AGENT_ID', 'agent-env')
    args = SimpleNamespace(agent=None)
    assert identity_mod.get_agent_id(args) == 'agent-env'

    assert identity_mod.validate_task_id('task-1') is None
    assert identity_mod.validate_task_id('BAD') is not None
    assert identity_mod.normalize_task_ids('task-1, task-2, task-1') == ['task-1', 'task-2']
    assert identity_mod.normalize_context_refs(['docs\\adr.md', 'docs/adr.md']) == ['docs/adr.md']
    assert identity_mod.normalize_context_refs(['docs\\spec.md', 'docs/spec.md', '']) == [
        'docs/spec.md'
    ]

    payload = {'ok': True}
    path = tmp_path / 'data.json'
    write_json_document_file(path, payload, indent=None)
    assert json_mod.read_json(path) == payload
    assert json_mod.read_json(tmp_path / 'missing.json') is None

    output_mod.emit_json({'ok': True}, json_lines=False)
    out = capsys.readouterr().out
    assert '"ok": true' in out
    output_mod.emit_json({'ok': True}, json_lines=True)
    out = capsys.readouterr().out.strip()
    assert out == '{"ok":true}'

    stamp = time_mod.now_ts()
    assert stamp.endswith('Z')
    assert time_mod.parse_ts(stamp) is not None
    assert time_mod.parse_ts('not-a-time') is None


def test_paths_and_files(monkeypatch, tmp_path):
    monkeypatch.setenv('AGENTS_DIR', str(tmp_path / 'agents'))
    paths_mod.get_paths.cache_clear()
    paths = paths_mod.get_paths()
    assert paths.base_dir == tmp_path / 'agents'
    paths_mod.ensure_layout()
    assert paths.base_dir.exists()
    assert paths.claims_dir.exists()
    assert paths.handoffs_dir.exists()
    assert paths.chronicle_file.exists()
<<<<<<< HEAD
    assert paths_mod.handoff_markdown_path('task-1') == tmp_path / 'agents' / 'handoffs' / 'task-1.md'
    assert paths_mod.handoff_json_path('task-1') == tmp_path / 'agents' / 'handoffs' / 'task-1.json'
    assert paths_mod.path_ref(paths_mod.handoff_json_path('task-1')) == (
        tmp_path / 'agents' / 'handoffs' / 'task-1.json'
    ).as_posix()
||||||| cdf0a5b61
    assert paths.events_file.exists()
=======
    assert (
        paths_mod.handoff_markdown_path('task-1') == tmp_path / 'agents' / 'handoffs' / 'task-1.md'
    )
    assert paths_mod.handoff_json_path('task-1') == tmp_path / 'agents' / 'handoffs' / 'task-1.json'
    assert (
        paths_mod.path_ref(paths_mod.handoff_json_path('task-1'))
        == (tmp_path / 'agents' / 'handoffs' / 'task-1.json').as_posix()
    )
>>>>>>> dev

    assert files_mod.normalize_files('a.py, b.py') == ['a.py', 'b.py']
    assert files_mod.normalize_files(['a.py', 'b.py']) == ['a.py', 'b.py']
    assert files_mod.normalize_file_entry('\\tmp\\file.txt') == '/tmp/file.txt'
    merged = files_mod.merge_files(['a'], ['a', 'b'], [''])
    assert merged == ['a', 'b']


def test_get_paths_prefers_current_checkout_root(monkeypatch, tmp_path):
    canonical_root = tmp_path / 'canonical'
    checkout_root = _make_repo_checkout(tmp_path / 'checkout')
    nested = checkout_root / 'packages' / 'di-effect-cli'
    nested.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(nested)
    monkeypatch.delenv('AGENTS_DIR', raising=False)
    monkeypatch.setattr(paths_mod, 'repo_root', lambda: canonical_root)
    paths_mod.get_paths.cache_clear()

    paths = paths_mod.get_paths()

    assert paths.root == checkout_root
    assert paths.base_dir == checkout_root / 'var' / 'tools' / 'agents'
    assert paths_mod.path_ref(paths_mod.handoff_json_path('task-1')) == (
        'var/tools/agents/handoffs/task-1.json'
    )
    paths_mod.get_paths.cache_clear()


def test_get_paths_shares_state_root_with_primary_checkout(monkeypatch, tmp_path):
    primary_root = tmp_path / 'primary'
    primary_root.mkdir(parents=True, exist_ok=True)
    (primary_root / '.git').mkdir(parents=True, exist_ok=True)
    write_toml_mapping(primary_root / 'pyproject.toml', {'project': {'name': 'di-effect'}})
    (primary_root / 'packages').mkdir(parents=True, exist_ok=True)
    (primary_root / '.config' / 'tooling' / 'agents').mkdir(parents=True, exist_ok=True)

    linked_root = tmp_path / 'linked'
    linked_root.mkdir(parents=True, exist_ok=True)
    linked_gitdir = primary_root / '.git' / 'worktrees' / 'linked'
    linked_gitdir.mkdir(parents=True, exist_ok=True)
    (linked_root / '.git').write_text(f'gitdir: {linked_gitdir.as_posix()}\n', encoding='utf-8')
    write_toml_mapping(linked_root / 'pyproject.toml', {'project': {'name': 'di-effect'}})
    (linked_root / 'packages').mkdir(parents=True, exist_ok=True)
    (linked_root / '.config' / 'tooling' / 'agents').mkdir(parents=True, exist_ok=True)

    monkeypatch.chdir(linked_root)
    monkeypatch.delenv('AGENTS_DIR', raising=False)
    monkeypatch.setattr(paths_mod, 'repo_root', lambda: primary_root)
    paths_mod.get_paths.cache_clear()

    paths = paths_mod.get_paths()

    assert paths.root == linked_root
    assert paths.state_root == primary_root
    assert paths.base_dir == primary_root / 'var' / 'tools' / 'agents'
    paths_mod.get_paths.cache_clear()


def test_get_paths_falls_back_to_canonical_root_outside_checkout(monkeypatch, tmp_path):
    canonical_root = _make_repo_checkout(tmp_path / 'canonical')
    outside = tmp_path / 'outside'
    outside.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(outside)
    monkeypatch.delenv('AGENTS_DIR', raising=False)
    monkeypatch.setattr(paths_mod, 'repo_root', lambda: canonical_root)
    monkeypatch.setattr(paths_mod, 'resolve_repo_root', lambda _path: outside)
    paths_mod.get_paths.cache_clear()

    paths = paths_mod.get_paths()

    assert paths.root == canonical_root
    assert paths.base_dir == canonical_root / 'var' / 'tools' / 'agents'
    paths_mod.get_paths.cache_clear()


def test_lock_and_claims(monkeypatch, tmp_path):
    lock_path = tmp_path / 'lock.file'
    with lock_mod.FileLock(lock_path, timeout=1):
        assert lock_path.exists()
    assert not lock_path.exists()

    lock_path.write_text('x', encoding='utf-8')
    os.utime(lock_path, (0, 0))

    def fake_time():
        return 1000.0

    monkeypatch.setattr(lock_mod.time, 'time', fake_time)
    assert lock_mod._lock_is_stale(lock_path) is True

    paths = _make_paths(tmp_path)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    claim_path = paths.claims_dir / 'task-1.lock'
    write_json_document_file(
        claim_path,
        {'task_id': 'task-1', 'agent': 'agent-1', 'ttl_minutes': 1},
        indent=None,
    )
    os.utime(claim_path, (0, 0))
    monkeypatch.setattr(claims_mod, 'get_paths', lambda: paths)
    claims = claims_mod.load_claims()
    assert claims['task-1']['stale'] is True
    assert claims_mod.claims_for_agent('agent-1', claims)

    claims_mod.touch_claim_file(claim_path)
    data = load_json_mapping_file(claim_path)
    assert 'touched' in data


def test_presence_and_events(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    paths.base_dir.mkdir(parents=True, exist_ok=True)
    paths.chronicle_file.parent.mkdir(parents=True, exist_ok=True)
    paths.chronicle_file.write_text('', encoding='utf-8')
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(presence_mod, 'get_paths', lambda: paths)
    monkeypatch.setattr(events_mod, 'get_paths', lambda: paths)
    monkeypatch.setattr(events_mod, 'ensure_layout', lambda: None)

    monkeypatch.setenv('AGENT_PROVIDER', 'provider-x')
    monkeypatch.setenv('AGENT_MODEL', 'model-y')
    monkeypatch.setenv('AGENT_CAPABILITIES', 'caps')

    presence_mod.write_agent_heartbeat('agent-1')
    heartbeats = presence_mod.load_agent_heartbeats()
    assert heartbeats
    assert heartbeats[0]['agent_id'] == 'agent-1'
    assert heartbeats[0]['provider'] == 'provider-x'
    assert heartbeats[0]['model'] == 'model-y'
    assert heartbeats[0]['capabilities'] == 'caps'

    events_mod.append_event({'type': 'note', 'agent': 'agent-1', 'message': 'hi'})
    events = events_mod.load_events()
    assert events
    assert events[0]['type'] == 'note'
    assert events[0]['event_id']
    assert events[0]['trace_id']
    assert events[0]['actor']['id'] == 'agent-1'
    assert events[0]['payload']['message'] == 'hi'
    chronicle_rows = (
        (tmp_path / 'var' / 'system' / 'chronicle.jsonl').read_text(encoding='utf-8').splitlines()
    )
    assert len(chronicle_rows) == 1
    chronicle_event = parse_json_mapping_text(chronicle_rows[0])
    assert chronicle_event['type'] == 'kernel.chronicle'
    assert chronicle_event['entry_kind'] == 'transition'
    assert chronicle_event['event_type'] == 'note'
    assert chronicle_event['message'] == 'hi'


def test_load_events_ignores_non_transition_chronicle_rows(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    paths.base_dir.mkdir(parents=True, exist_ok=True)
    paths.chronicle_file.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        paths.chronicle_file,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'plan',
                'recorded_at_utc': '2026-04-08T00:00:00Z',
            },
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'transition',
                'event_type': 'task.add',
                'recorded_at_utc': '2026-04-08T00:01:00Z',
                'task_id': 'task-1',
                'actor': {'kind': 'agent', 'id': 'agent-1'},
                'payload': {
                    'type': 'task.add',
                    'task_id': 'task-1',
                    'title': 'Task 1',
                    'status': 'next',
                    'recommended_lane': 'kernel',
                    'kernel_compaction_frontload': True,
                    'compaction_required': True,
                    'transition_reuse_decisions': ['extract'],
                    'subject_ids': ['repo.kernel'],
                    'transition_ids': ['transition.commit.repo.kernel'],
                },
            },
        ],
    )
    monkeypatch.setattr(events_mod, 'get_paths', lambda: paths)

    events = events_mod.load_events()

    assert events == [
        {
            'type': 'task.add',
            'task_id': 'task-1',
            'title': 'Task 1',
            'status': 'next',
            'ts': '2026-04-08T00:01:00Z',
            'agent': 'agent-1',
            'actor': {'kind': 'agent', 'id': 'agent-1'},
            'recommended_lane': 'kernel',
            'kernel_compaction_frontload': True,
            'compaction_required': True,
            'transition_reuse_decisions': ['extract'],
            'subject_ids': ['repo.kernel'],
            'transition_ids': ['transition.commit.repo.kernel'],
            'payload': {
                'type': 'task.add',
                'task_id': 'task-1',
                'title': 'Task 1',
                'status': 'next',
                'recommended_lane': 'kernel',
                'kernel_compaction_frontload': True,
                'compaction_required': True,
                'transition_reuse_decisions': ['extract'],
                'subject_ids': ['repo.kernel'],
                'transition_ids': ['transition.commit.repo.kernel'],
            },
        }
    ]


def test_state_build_and_counts(monkeypatch):
    events = [
        {'type': 'task.add', 'task_id': 'task-1', 'title': 'T1', 'status': 'next'},
        {'type': 'task.update', 'task_id': 'task-1', 'scope': 'core'},
        {'type': 'task.move', 'task_id': 'task-1', 'status': 'now'},
        {
            'payload': {
                'type': 'task.update',
                'task_id': 'task-1',
                'responsible_agent_id': 'agent-1',
                'recommended_lane': 'kernel',
                'kernel_compaction_frontload': True,
                'compaction_required': True,
                'transition_reuse_decisions': ['extract'],
                'subject_ids': ['repo.kernel'],
                'transition_ids': ['transition.commit.repo.kernel'],
            }
        },
        {'type': 'claim', 'task_id': 'task-1', 'agent': 'agent-1'},
        {'type': 'release', 'task_id': 'task-1', 'status': 'done'},
        {
            'type': 'task.handoff',
            'task_id': 'task-1',
            'handoff_json_ref': 'agents/handoffs/task-1.json',
            'handoff_next_action': 'Run targeted gates.',
            'handoff_updated': '2026-03-01T02:00:00Z',
            'transition_capsule': {
                'subject_kind': 'task',
                'subject_id': 'task-1',
                'execution_id': 'exec-1',
                'next_action': 'Run targeted gates.',
            },
        },
        {
            'type': 'note',
            'task_id': 'task-1',
            'ts': '2026-03-01T00:00:00Z',
            'message': 'commit abcd',
        },
        {
            'type': 'note',
            'task_id': 'task-1',
            'ts': '2026-03-01T01:00:00Z',
            'message': 'push origin',
        },
    ]
    tasks, notes = state_mod.build_state(events)
    assert 'task-1' in tasks
    assert notes
    assert tasks['task-1']['responsible_agent_id'] == 'agent-1'
    assert tasks['task-1']['recommended_lane'] == 'kernel'
    assert tasks['task-1']['kernel_compaction_frontload'] is True
    assert tasks['task-1']['compaction_required'] is True
    assert tasks['task-1']['transition_reuse_decisions'] == ['extract']
    assert tasks['task-1']['subject_ids'] == ['repo.kernel']
    assert tasks['task-1']['transition_ids'] == ['transition.commit.repo.kernel']
    assert tasks['task-1']['transition_capsule']['subject_kind'] == 'task'
    assert tasks['task-1']['transition_capsule']['subject_id'] == 'task-1'
    assert tasks['task-1']['transition_capsule']['execution_id'] == 'exec-1'
    assert tasks['task-1']['last_commit_ts'] == '2026-03-01T00:00:00Z'
    assert tasks['task-1']['last_push_ts'] == '2026-03-01T01:00:00Z'
    counts = state_mod.status_counts(tasks)
    assert counts['done'] == 1

    monkeypatch.setattr(state_mod, 'load_events', lambda: events)
    assert state_mod.task_exists('task-1') is True


def test_state_build_preserves_handoff_capsule_without_task_level_mirrors():
    tasks, _ = state_mod.build_state(
        [
            {'type': 'task.add', 'task_id': 'task-1', 'title': 'T1', 'status': 'now'},
            {
                'type': 'task.handoff',
                'task_id': 'task-1',
                'handoff_json_ref': 'agents/handoffs/task-1.json',
                'transition_capsule': {
                    'subject_kind': 'task',
                    'subject_id': 'task-1',
                    'execution_id': 'exec-1',
                    'updated': '2026-03-01T02:00:00Z',
                    'next_action': 'Resume from capsule only.',
                },
            },
        ]
    )

    assert tasks['task-1']['handoff_json_ref'] == 'agents/handoffs/task-1.json'
    assert tasks['task-1']['transition_capsule']['execution_id'] == 'exec-1'
    assert tasks['task-1']['transition_capsule']['next_action'] == 'Resume from capsule only.'
    assert tasks['task-1']['transition_capsule']['updated'] == '2026-03-01T02:00:00Z'
    assert 'handoff_next_action' not in tasks['task-1']
    assert 'handoff_updated' not in tasks['task-1']


def test_state_build_derives_handoff_json_ref_from_legacy_markdown_ref():
    tasks, _ = state_mod.build_state(
        [
            {'type': 'task.add', 'task_id': 'task-1', 'title': 'T1', 'status': 'now'},
            {
                'type': 'task.handoff',
                'task_id': 'task-1',
                'handoff_ref': 'agents/handoffs/task-1.md',
            },
        ]
    )

    assert tasks['task-1']['handoff_json_ref'] == 'agents/handoffs/task-1.json'
    assert 'handoff_ref' not in tasks['task-1']


def test_push_cooldown_reason_reads_payload_backed_note_event():
    reason = commit_coordination_mod.push_cooldown_reason(
        events=[
            {
                'ts': '2099-01-01T00:00:00Z',
                'payload': {
                    'type': 'note',
                    'task_id': 'task-2',
                    'agent': 'agent-2',
                    'message': 'push origin',
                },
            }
        ],
        task_id='task-1',
        agent_id='agent-1',
        cooldown_seconds=3600,
    )

    assert 'task-2' in reason
    assert 'agent-2' in reason


def test_state_projection_states():
    tasks = {
        't-intake': {
            'id': 't-intake',
            'title': 'Intake',
            'status': 'next',
            'scope': '',
            'goal': '',
            'acceptance': [],
            'risk_budget': '',
            'responsible_agent_id': '',
            'files': [],
        },
        't-ready': {
            'id': 't-ready',
            'title': 'Ready',
            'status': 'next',
            'scope': 'core',
            'goal': 'Ship safely',
            'acceptance': ['tests pass'],
            'risk_budget': 'medium',
            'responsible_agent_id': 'agent-1',
            'files': ['a.py'],
        },
        't-claimed': {
            'id': 't-claimed',
            'title': 'Claimed',
            'status': 'next',
            'scope': 'core',
            'goal': 'Claimed task',
            'acceptance': ['tests pass'],
            'risk_budget': 'low',
            'responsible_agent_id': 'agent-1',
            'files': ['b.py'],
        },
        't-impl': {
            'id': 't-impl',
            'title': 'Implementing',
            'status': 'now',
            'scope': 'core',
            'goal': 'Implement',
            'acceptance': ['tests pass'],
            'risk_budget': 'low',
            'responsible_agent_id': 'agent-1',
            'files': ['c.py'],
        },
        't-validating': {
            'id': 't-validating',
            'title': 'Validating',
            'status': 'now',
            'scope': 'core',
            'goal': 'Validate',
            'acceptance': ['tests pass'],
            'risk_budget': 'low',
            'responsible_agent_id': 'agent-1',
            'files': ['d.py'],
        },
        't-committable': {
            'id': 't-committable',
            'title': 'Committable',
            'status': 'now',
            'scope': 'core',
            'goal': 'Commit',
            'acceptance': ['tests pass'],
            'risk_budget': 'low',
            'responsible_agent_id': 'agent-1',
            'files': ['e.py'],
        },
        't-merged': {
            'id': 't-merged',
            'title': 'Merged',
            'status': 'done',
            'scope': 'core',
            'goal': 'Merge',
            'acceptance': ['tests pass'],
            'risk_budget': 'low',
            'responsible_agent_id': 'agent-1',
            'files': ['f.py'],
        },
        't-blocked': {
            'id': 't-blocked',
            'title': 'Blocked',
            'status': 'blocked',
            'scope': 'core',
            'goal': 'Blocked',
            'acceptance': ['tests pass'],
            'risk_budget': 'low',
            'responsible_agent_id': 'agent-1',
            'files': ['g.py'],
        },
        't-learned': {
            'id': 't-learned',
            'title': 'Learned',
            'status': 'done',
            'scope': 'core',
            'goal': 'Learn',
            'acceptance': ['tests pass'],
            'risk_budget': 'low',
            'responsible_agent_id': 'agent-1',
            'files': ['h.py'],
        },
    }
    claims = {
        't-claimed': {'task_id': 't-claimed', 'agent': 'agent-1', 'stale': False},
        't-impl': {'task_id': 't-impl', 'agent': 'agent-1', 'stale': False},
        't-validating': {'task_id': 't-validating', 'agent': 'agent-1', 'stale': False},
        't-committable': {'task_id': 't-committable', 'agent': 'agent-1', 'stale': False},
    }
    events = [
        {'type': 'note', 'task_id': 't-validating', 'message': 'validate fast passed'},
        {'type': 'note', 'task_id': 't-committable', 'message': 'commit deadbeef'},
        {'type': 'note', 'task_id': 't-learned', 'message': 'learned: captured postmortem'},
    ]
    projection = projection_mod.build_state_projection(tasks, claims, events)
    assert projection['t-intake']['state'] == 'intake'
    assert projection['t-ready']['state'] == 'ready'
    assert projection['t-claimed']['state'] == 'claimed'
    assert projection['t-impl']['state'] == 'implementing'
    assert projection['t-validating']['state'] == 'validating'
    assert projection['t-committable']['state'] == 'committable'
    assert projection['t-merged']['state'] == 'merged'
    assert projection['t-blocked']['state'] == 'blocked'
    assert projection['t-learned']['state'] == 'learned'

    warnings = projection_mod.state_projection_warnings(tasks, projection)
    assert any('t-intake' in warning for warning in warnings)
    counts = projection_mod.state_projection_counts(projection)
    assert counts['intake'] == 1
    assert counts['ready'] == 1
    assert counts['claimed'] == 1
    assert counts['implementing'] == 1
    assert counts['validating'] == 1
    assert counts['committable'] == 1
    assert counts['merged'] == 1
    assert counts['blocked'] == 1
    assert counts['learned'] == 1


def test_score_analyze_and_select():
    tasks = {
        't1': {
            'id': 't1',
            'title': 'UNDEFINED',
            'status': 'now',
            'files': ['a.py'],
            'priority': 1,
            'updated': time_mod.now_ts(),
            'reason': '',
        },
        't2': {
            'id': 't2',
            'title': 'Task 2',
            'status': 'blocked',
            'files': ['a.py', 'b.py'],
            'priority': 0,
            'updated': time_mod.now_ts(),
            'reason': '',
        },
    }
    claims = {
        't2': {'task_id': 't2', 'agent': 'agent-2', 'stale': True},
        'ghost': {'task_id': 'ghost', 'agent': 'agent-3', 'stale': False},
    }
    analysis = score_mod.analyze_state(tasks, claims)
    assert analysis['warnings']
    assert analysis['suggestions']

    score_config = {
        'status_weight': {'now': 10, 'next': 5, 'blocked': 1},
        'priority_weight': 2,
        'unclaimed_bonus': 1,
        'now_without_claim_bonus': 2,
        'stale_claim_bonus': 3,
        'overlap_penalty': 1,
        'missing_title_penalty': 1,
        'missing_files_penalty': 1,
        'blocked_missing_reason_penalty': 1,
        'age_minutes_weight': 0.1,
        'max_age_bonus': 5,
    }
    candidate = score_mod.select_candidate(tasks, claims, True, True, score_config)
    assert candidate
    assert candidate['task_id'] in {'t1', 't2'}


def test_coordination_state_tracks_shared_owner_and_blocked_overlap():
    tasks = {
        't1': {
            'id': 't1',
            'title': 'Task 1',
            'status': 'now',
            'files': ['shared.py', 'private.py'],
            'shared_files': ['shared.py'],
            'shared_file_owner_task_id': 't1',
        },
        't2': {
            'id': 't2',
            'title': 'Task 2',
            'status': 'next',
            'files': ['shared.py', 'conflict.py'],
            'shared_files': ['shared.py'],
            'shared_file_owner_task_id': 't1',
        },
        't3': {
            'id': 't3',
            'title': 'Task 3',
            'status': 'next',
            'files': ['conflict.py'],
            'shared_files': [],
            'shared_file_owner_task_id': '',
        },
    }
    claims = {
        't1': {'task_id': 't1', 'agent': 'agent-1', 'stale': False},
        't2': {'task_id': 't2', 'agent': 'agent-2', 'stale': False},
    }
    coordination = coordination_mod.build_coordination_state(tasks, claims)
    assert coordination['files']['shared.py']['status'] == 'shared-owned'
    assert coordination['files']['shared.py']['owner_task_id'] == 't1'
    assert 'shared.py' in coordination['tasks']['t1']['owned_shared_files']
    assert 'shared.py' in coordination['tasks']['t2']['non_owned_shared_files']
    assert coordination['files']['conflict.py']['status'] == 'blocked'
    assert 'conflict.py' in coordination['tasks']['t2']['blocked_overlap_files']


def test_execution_mode_reports_split_authority(monkeypatch):
    monkeypatch.setattr(
        execution_mode_mod,
        'resolve_control_plane_lock_status',
        lambda *args, **kwargs: {
            'provider': 'youtrack',
            'single_master_provider': 'youtrack',
            'control_plane_locked': True,
            'ready': False,
            'missing_env': ['DI_EFFECT_YOUTRACK_TOKEN'],
        },
    )

    payload = execution_mode_mod.build_execution_mode(local_task_count=3)

    assert payload['mode'] == 'local-first-split-authority'
    assert payload['mutation_plane'] == 'control_plane'
    assert payload['authority_plane'] == 'youtrack'
    assert payload['direct_provider_mutations'] is False
    assert payload['runtime_task_count'] == 3
    assert payload['local_only_operations']
    assert 'the local agents runtime rooted at' in payload['summary']
<<<<<<< HEAD
    assert any(
        'the local agents runtime rooted at' in warning for warning in payload['warnings']
    )
||||||| cdf0a5b61
=======
    assert any('the local agents runtime rooted at' in warning for warning in payload['warnings'])
>>>>>>> dev
    assert any('DI_EFFECT_YOUTRACK_TOKEN' in warning for warning in payload['warnings'])


def test_execution_mode_reports_aligned_local_authority(monkeypatch):
    monkeypatch.setattr(
        execution_mode_mod,
        'resolve_control_plane_lock_status',
        lambda *args, **kwargs: {
            'provider': 'control_plane',
            'single_master_provider': 'control_plane',
            'control_plane_locked': True,
            'ready': True,
            'missing_env': [],
        },
    )

    payload = execution_mode_mod.build_execution_mode(local_task_count=1)

    assert payload['mode'] == 'aligned-local-authority'
    assert payload['authority_plane'] == 'control_plane'
    assert payload['direct_provider_mutations'] is True
    assert payload['provider_projection_active'] is True
    assert payload['local_only_operations'] == []
    assert 'the local agents runtime rooted at' in payload['summary']
    assert payload['warnings'] == []


def test_execution_mode_reports_runtime_root_from_override(monkeypatch, tmp_path: Path) -> None:
    checkout_root = tmp_path / 'checkout'
    shared_agents_dir = tmp_path / 'shared-agents'
    monkeypatch.setattr(
        execution_mode_mod,
        'resolve_control_plane_lock_status',
        lambda *args, **kwargs: {
            'provider': 'control_plane',
            'single_master_provider': 'control_plane',
            'control_plane_locked': True,
            'ready': True,
            'missing_env': [],
        },
    )
    monkeypatch.setattr(
        execution_mode_mod,
        'get_paths',
        lambda: SimpleNamespace(root=checkout_root, base_dir=shared_agents_dir),
    )

    payload = execution_mode_mod.build_execution_mode(local_task_count=1)

    assert payload['runtime_state_root'] == shared_agents_dir.as_posix()
    assert shared_agents_dir.as_posix() in payload['summary']


def test_score_analyze_reports_cadence_and_push_pending():
    tasks = {
        't1': {
            'id': 't1',
            'title': 'Task 1',
            'status': 'now',
            'files': ['a.py'],
            'priority': 1,
            'updated': time_mod.now_ts(),
            'reason': '',
            'commit_cadence_minutes': 5,
            'last_commit_ts': '2026-01-01T00:00:00Z',
            'last_push_ts': '2025-12-31T00:00:00Z',
        }
    }
    claims = {'t1': {'task_id': 't1', 'agent': 'agent-1', 'stale': False}}
    analysis = score_mod.analyze_state(tasks, claims)
    assert any('missed commit cadence' in warning for warning in analysis['warnings'])
    assert any('Push t1 when ready' in suggestion for suggestion in analysis['suggestions'])


def test_git_helpers(monkeypatch, tmp_path):
    class DummyResult:
        def __init__(self, returncode=0, stdout='', stderr=''):
            self.returncode = returncode
            self.stdout = stdout
            self.stderr = stderr

    def fake_git_run(args):
        if args[:2] == ['status', '--porcelain']:
            stdout = ' M file.txt\x00?? new.txt\x00R  old.txt\x00new.txt\x00'
            return DummyResult(stdout=stdout)
        if args[:2] == ['diff', '--cached']:
            return DummyResult(stdout='file.txt\x00')
        if args[:2] == ['rev-parse', '--abbrev-ref']:
            return DummyResult(stdout='main\n')
        if args[:2] == ['show-ref', '--verify']:
            return DummyResult(returncode=0)
        if args[:2] == ['diff', '--numstat']:
            return DummyResult(stdout='10\t2\tfile.txt\n-\t-\tbin.dat\n')
        return DummyResult(returncode=0)

    monkeypatch.setattr(git_status_mod, 'git_run', fake_git_run)
    monkeypatch.setattr(git_branches_mod, 'git_run', fake_git_run)
    monkeypatch.setattr(git_diff_mod, 'git_run', fake_git_run)

    entries = git_status_mod.git_status_entries()
    assert entries
    assert any(entry['rename_from'] for entry in entries)

    files = git_status_mod.git_status_files()
    assert 'file.txt' in files

    assert git_status_mod.git_is_clean(entries) is False
    assert git_status_mod.git_has_staged_changes() is True
    assert git_branches_mod.git_current_branch() == 'main'
    assert git_branches_mod.git_branch_exists('main') is True

    stats = git_diff_mod.git_diff_numstat(['file.txt', 'bin.dat'])
    assert stats['file.txt'] == (10, 2)
    assert stats['bin.dat'] == (None, None)

    file_path = tmp_path / 'lines.txt'
    file_path.write_text('a\nB\n', encoding='utf-8')
    assert git_diff_mod.git_count_file_lines(file_path) == 3

    assert git_branches_mod.normalize_branch_name('hello world') == 'hello-world'


def test_board_sync(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    paths.base_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(board_mod, 'get_paths', lambda: paths)
    monkeypatch.setattr(board_mod, 'load_events', list)
    monkeypatch.setattr(board_mod, 'load_executions', dict)
<<<<<<< HEAD
    monkeypatch.setattr(board_mod, 'current_execution_for_task', lambda task_id, executions=None: {})
||||||| cdf0a5b61
=======
    monkeypatch.setattr(
        board_mod, 'current_execution_for_task', lambda task_id, executions=None: {}
    )
>>>>>>> dev
    monkeypatch.setattr(board_mod, 'now_ts', lambda: '2026-02-28T00:00:00Z')
    monkeypatch.setattr(
        board_mod,
        'build_execution_mode',
        lambda **kwargs: {
            'summary': 'agents CLI mutates the local agents runtime rooted at /tmp/agents-runtime; configured authority plane is youtrack',
            'authority_plane': 'youtrack',
            'provider_status': {'control_plane_locked': True, 'ready': False},
            'warnings': [
                'Configured authority plane is youtrack, but this CLI writes task state to the local agents runtime rooted at /tmp/agents-runtime.'
            ],
        },
    )
    monkeypatch.setattr(
        board_mod,
        'build_state',
        lambda events: (
            {
                't1': {
                    'id': 't1',
                    'title': 'Task 1',
                    'status': 'now',
                    'responsible_agent_id': 'agent-1',
                    'files': ['a.py'],
                    'shared_files': ['a.py'],
                    'shared_file_owner_task_id': 't1',
                    'commit_cadence_minutes': 30,
                    'last_commit_ts': '2026-02-28T00:00:00Z',
                    'last_push_ts': '2026-02-27T00:00:00Z',
                },
                't2': {
                    'id': 't2',
                    'title': 'Task 2',
                    'status': 'blocked',
                    'reason': 'waiting',
                    'files': ['a.py'],
                    'shared_files': ['a.py'],
                    'shared_file_owner_task_id': 't1',
                },
            },
            [{'ts': '2026-02-28', 'agent': 'agent-1', 'message': 'note'}],
        ),
    )
    monkeypatch.setattr(
        board_mod,
        'load_claims',
        lambda: {'t1': {'task_id': 't1', 'agent': 'agent-1', 'stale': False}},
    )
    monkeypatch.setattr(
        board_mod,
        'load_agent_heartbeats',
        lambda: [{'agent_id': 'agent-1', 'age_seconds': 120, 'host': 'host'}],
    )

    board_mod.sync_board()
    content = paths.board_file.read_text(encoding='utf-8')
    assert 'Agent Board' in content
    assert 'Task 1' in content
    assert 'Task 2' in content
    assert 'Execution mode:' in content
    assert 'Authority provider: youtrack' in content
    assert 'Execution warnings:' in content
    assert 'State projection:' in content
    assert 'projection:' in content
    assert 'responsible-agent: agent-1' in content
    assert 'shared-file-owner-task: t1' in content
    assert 'push: pending' in content


def test_board_sync_reads_handoff_continuity_from_transition_capsule(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    paths.base_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(board_mod, 'get_paths', lambda: paths)
    monkeypatch.setattr(board_mod, 'load_events', list)
    monkeypatch.setattr(board_mod, 'load_executions', dict)
<<<<<<< HEAD
    monkeypatch.setattr(board_mod, 'current_execution_for_task', lambda task_id, executions=None: {})
||||||| cdf0a5b61
=======
    monkeypatch.setattr(
        board_mod, 'current_execution_for_task', lambda task_id, executions=None: {}
    )
>>>>>>> dev
    monkeypatch.setattr(board_mod, 'now_ts', lambda: '2026-02-28T00:00:00Z')
    monkeypatch.setattr(
        board_mod,
        'build_execution_mode',
        lambda **kwargs: {
            'summary': 'local-first',
            'authority_plane': 'control_plane',
            'provider_status': {'control_plane_locked': False, 'ready': True},
            'warnings': [],
        },
    )
    monkeypatch.setattr(
        board_mod,
        'build_state',
        lambda events: (
            {
                't1': {
                    'id': 't1',
                    'title': 'Task 1',
                    'status': 'next',
                    'transition_capsule': {
                        'subject_kind': 'task',
                        'subject_id': 't1',
                        'execution_disposition': 'handoff',
                        'next_action': 'Run targeted gates before resuming implementation.',
                    },
                }
            },
            [],
        ),
    )
    monkeypatch.setattr(board_mod, 'load_claims', dict)
    monkeypatch.setattr(board_mod, 'load_agent_heartbeats', list)

    board_mod.sync_board()

    content = paths.board_file.read_text(encoding='utf-8')
    assert 'handoff: ready' in content
    assert 'execution: handoff' in content
    assert 'next: Run targeted gates before resuming' in content


def test_config_load(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    monkeypatch.setattr(config_mod, 'get_paths', lambda: paths)

    score_path = tmp_path / 'score.toml'
    write_toml_mapping(score_path, {'status_weight': {'now': 1}})
    score_config = config_mod.load_score_config(str(score_path))
    assert score_config['status_weight']['now'] == 1

    git_path = tmp_path / 'git.toml'
    write_toml_mapping_file(git_path, {'enabled': True, 'max_files': 3})
    git_config = config_mod.load_git_config(str(git_path))
    assert git_config['enabled'] is True
    assert git_config['max_files'] == 3

    try:
        config_mod.load_score_config(str(tmp_path / 'bad.txt'))
        assert False, 'Expected ConfigError'
    except ConfigError:
        pass


def test_score_config_uses_repo_default_file(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    monkeypatch.setattr(config_mod, 'get_paths', lambda: paths)
    config_dir = tmp_path / '.config' / 'tooling' / 'agents'
    config_dir.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(config_dir / 'score.toml', {'status_weight': {'now': 7}})

    score_config = config_mod.load_score_config(None)
    assert score_config['status_weight']['now'] == 7


def test_score_config_falls_back_when_override_parse_fails(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    monkeypatch.setattr(config_mod, 'get_paths', lambda: paths)
    config_dir = tmp_path / '.config' / 'tooling' / 'agents'
    config_dir.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(config_dir / 'score.toml', {'status_weight': {'now': 9}})

    broken_override = tmp_path / 'score-broken.toml'
    # Intentionally invalid TOML: allow_direct_toml_write
    broken_override.write_text('not = [', encoding='utf-8')

    score_config = config_mod.load_score_config(str(broken_override))
    assert score_config['status_weight']['now'] == 9
