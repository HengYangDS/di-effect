"""Tests agent coordination awareness handoff and scope projections."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_cli.agents.state.analysis.awareness.model import build_coordination_awareness
from tests._json import write_json_mapping_file
from tests.unit.di_effect_cli._control_plane import make_agents_paths

# ============================================================================
# Tests
# ============================================================================


def test_build_coordination_awareness_projects_unread_handoffs_and_sync_targets() -> None:
    tasks = {
        'task-a': {
            'id': 'task-a',
            'title': 'Task A',
            'status': 'next',
            'responsible_agent_id': 'agent-a',
            'depends_on_task_ids': ['task-b'],
            'context_refs': ['docs/runtime.md'],
            'subject_ids': ['repo.kernel'],
            'handoff_json_ref': 'var/tools/agents/handoffs/task-a.json',
            'transition_capsule': {
                'execution_disposition': 'handoff',
                'next_action': 'Run targeted proof before resuming.',
            },
        },
        'task-b': {
            'id': 'task-b',
            'title': 'Task B',
            'status': 'now',
            'responsible_agent_id': 'agent-b',
            'context_refs': ['docs/runtime.md'],
            'subject_ids': ['repo.kernel'],
        },
    }
    leases = {
        'task-b': {
            'task_id': 'task-b',
            'agent': 'agent-b',
            'stale': False,
        }
    }
    events = [
        {
            'type': 'note',
            'agent': 'agent-b',
            'task_id': 'task-b',
            'related_task_ids': ['task-a'],
            'message': 'Merged the shared runtime locator patch.',
            'ts': '2026-04-21T10:00:00Z',
            'event_id': 'evt-1',
        },
        {
            'type': 'lease.acquire',
            'agent': 'agent-b',
            'task_id': 'task-b',
            'ts': '2026-04-21T10:01:00Z',
            'event_id': 'evt-2',
        },
    ]
    coordination = {
        'warnings': [],
        'tasks': {
            'task-a': {
                'foreign_active_overlap_task_ids': ['task-b'],
            },
            'task-b': {
                'foreign_active_overlap_task_ids': ['task-a'],
            },
        },
        'files': {},
    }
    heartbeats = [
        {
            'agent_id': 'agent-a',
            'observed_ts': '2026-04-21T09:59:00Z',
            'age_seconds': 10,
        },
        {
            'agent_id': 'agent-b',
            'observed_event_id': 'evt-2',
            'observed_ts': '2026-04-21T10:01:00Z',
            'age_seconds': 10,
            'active_task_ids': ['task-b'],
        },
    ]

    awareness = build_coordination_awareness(tasks, leases, events, coordination, heartbeats)

    agent_a = awareness['agents']['agent-a']
    assert agent_a['handoff_task_ids'] == ['task-a']
    assert agent_a['closeout_gap_task_ids'] == ['task-a']
    assert agent_a['conflict_task_ids'] == ['task-a']
    assert agent_a['unread_count'] == 2
    assert agent_a['sync_targets'] == [
        {
            'agent_id': 'agent-b',
            'task_ids': ['task-b'],
            'reasons': ['dependency', 'overlap', 'context', 'subject', 'note'],
        }
    ]
    assert agent_a['inbox'][0]['kind'] == 'handoff'
    assert awareness['summary']['agents_with_unread'] == 1
    assert awareness['summary']['pending_handoffs'] == 1
    assert awareness['summary']['pending_closeout_gaps'] == 1
    assert 'Agent agent-a has handoff-ready tasks: task-a.' in awareness['warnings']
    assert (
        'Agent agent-a has handoff tasks missing closeout fields: task-a.' in awareness['warnings']
    )


def test_build_coordination_awareness_projects_closeout_plan_from_handoff_json_truth(
    tmp_path: Path,
) -> None:
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    paths.handoffs_dir.mkdir(parents=True, exist_ok=True)
    write_json_mapping_file(
        paths.handoffs_dir / 'task-a.json',
        {
            'task_id': 'task-a',
            'agent_id': 'agent-a',
            'status': 'next',
            'task_branch': 'task/task-a',
            'execution_id': 'exec-1',
            'execution_disposition': 'handoff',
            'next_action': 'Finish the proof pack.',
            'spec_refs': ['openspec/changes/kernel-convergence/proposal.md'],
            'transition_capsule': {
                'subject_kind': 'task',
                'subject_id': 'task-a',
                'execution_id': 'exec-1',
                'execution_disposition': 'handoff',
                'next_action': 'Finish the proof pack.',
                'spec_refs': ['openspec/changes/kernel-convergence/proposal.md'],
            },
        },
        indent=2,
    )

    awareness = build_coordination_awareness(
        {
            'task-a': {
                'id': 'task-a',
                'title': 'Task A',
                'status': 'next',
                'responsible_agent_id': 'agent-a',
                'handoff_json_ref': 'agents/handoffs/task-a.json',
            }
        },
        {},
        [],
        {'warnings': [], 'tasks': {}, 'files': {}},
        [
            {
                'agent_id': 'agent-a',
                'coordination_task_ids': ['task-a'],
                'age_seconds': 10,
            }
        ],
        paths=paths,
    )

    assert awareness['tasks']['task-a']['handoff_json_ref'] == 'agents/handoffs/task-a.json'
    assert awareness['tasks']['task-a']['closeout_plan']['state'] == 'closeout-gap'
    assert awareness['tasks']['task-a']['closeout_plan']['next_action'] == (
        'Finish the proof pack.'
    )
    assert awareness['agents']['agent-a']['tail_close_task_ids'] == ['task-a']
    assert awareness['agents']['agent-a']['tail_close_plans'] == [
        {
            'task_id': 'task-a',
            'state': 'closeout-gap',
            'label': 'closeout residue',
            'next_action': 'Finish the proof pack.',
            'closeout_gap_fields': [
                'owner_surface',
                'proof_closure',
                'file_manifest',
            ],
            'proof_commands': ['di-effect test run --kernel-convergence-close-first'],
            'closeout_commands': ['di-effect repo task-branch closeout task/task-a [--delete]'],
        }
    ]


def test_build_coordination_awareness_derives_handoff_sync_targets_from_peer_task_scope() -> None:
    tasks = {
        'task-a': {
            'id': 'task-a',
            'title': 'Task A',
            'status': 'next',
            'responsible_agent_id': 'agent-a',
        }
    }
    leases = {}
    events = [
        {
            'type': 'lease.release',
            'agent': 'agent-a',
            'task_id': 'task-a',
            'status': 'next',
            'ts': '2026-04-21T10:02:00Z',
            'event_id': 'evt-3',
        }
    ]
    coordination = {'warnings': [], 'tasks': {}, 'files': {}}
    heartbeats = [
        {
            'agent_id': 'agent-a',
            'coordination_task_ids': ['task-a'],
            'observed_event_id': 'evt-3',
            'observed_ts': '2026-04-21T10:02:00Z',
            'age_seconds': 10,
        },
        {
            'agent_id': 'agent-b',
            'coordination_task_ids': ['task-a'],
            'observed_ts': '2026-04-21T10:00:00Z',
            'age_seconds': 10,
        },
    ]

    awareness = build_coordination_awareness(tasks, leases, events, coordination, heartbeats)

    agent_a = awareness['agents']['agent-a']
    assert agent_a['handoff_task_ids'] == []
    assert agent_a['closeout_gap_task_ids'] == []
    assert agent_a['sync_targets'] == [
        {
            'agent_id': 'agent-b',
            'task_ids': ['task-a'],
            'reasons': ['handoff'],
            'peer_unread_task_ids': ['task-a'],
            'peer_unread_event_ids': ['evt-3'],
            'peer_unread_count': 1,
        }
    ]


def test_build_coordination_awareness_counts_pending_handoffs_once_per_task() -> None:
    tasks = {
        'task-a': {
            'id': 'task-a',
            'title': 'Task A',
            'status': 'next',
            'responsible_agent_id': 'agent-a',
            'handoff_json_ref': 'agents/handoffs/task-a.json',
            'transition_capsule': {
                'execution_disposition': 'handoff',
            },
        }
    }
    awareness = build_coordination_awareness(
        tasks,
        {},
        [],
        {'warnings': [], 'tasks': {}, 'files': {}},
        [
            {
                'agent_id': 'agent-a',
                'coordination_task_ids': ['task-a'],
                'age_seconds': 10,
            },
            {
                'agent_id': 'agent-b',
                'coordination_task_ids': ['task-a'],
                'age_seconds': 10,
            },
        ],
    )

    assert awareness['agents']['agent-a']['handoff_task_ids'] == ['task-a']
    assert awareness['agents']['agent-a']['closeout_gap_task_ids'] == ['task-a']
    assert awareness['agents']['agent-b']['handoff_task_ids'] == ['task-a']
    assert awareness['agents']['agent-b']['closeout_gap_task_ids'] == ['task-a']
    assert awareness['summary']['pending_handoffs'] == 1
    assert awareness['summary']['pending_closeout_gaps'] == 1


def test_build_coordination_awareness_summarizes_forced_lease_acquire_override_reasons() -> None:
    awareness = build_coordination_awareness(
        {
            'task-a': {
                'id': 'task-a',
                'title': 'Task A',
                'status': 'next',
                'responsible_agent_id': 'agent-a',
            }
        },
        {},
        [
            {
                'type': 'lease.acquire',
                'agent': 'agent-a',
                'task_id': 'task-a',
                'force_override_reasons': ['closeout-debt-override'],
                'force_note': 'Resume forced closeout before opening more scope.',
                'ts': '2026-04-21T10:03:00Z',
                'event_id': 'evt-4',
            }
        ],
        {'warnings': [], 'tasks': {}, 'files': {}},
        [
            {
                'agent_id': 'agent-b',
                'coordination_task_ids': ['task-a'],
                'observed_ts': '2026-04-21T10:00:00Z',
                'age_seconds': 10,
            }
        ],
    )

    assert awareness['recent_events'][-1]['summary'] == (
        'agent-a leased task-a '
        '[force: closeout-debt-override; note: Resume forced closeout before opening more sc...]'
    )


def test_build_coordination_awareness_surfaces_active_break_glass_tasks_from_leases() -> None:
    awareness = build_coordination_awareness(
        {
            'task-a': {
                'id': 'task-a',
                'title': 'Task A',
                'status': 'now',
                'responsible_agent_id': 'agent-a',
            }
        },
        {
            'task-a': {
                'task_id': 'task-a',
                'agent': 'agent-a',
                'stale': False,
                'forced': True,
                'force_override_reasons': ['closeout-debt-override'],
                'force_note': 'Close the forced lane before opening fresh scope.',
            }
        },
        [],
        {'warnings': [], 'tasks': {}, 'files': {}},
        [
            {
                'agent_id': 'agent-a',
                'active_task_ids': ['task-a'],
                'observed_ts': '2026-04-21T10:03:00Z',
                'age_seconds': 10,
            }
        ],
    )

    assert awareness['summary']['active_break_glass_tasks'] == 1
    assert awareness['tasks']['task-a']['closeout_plan']['state'] == 'break-glass-debt'
    assert awareness['tasks']['task-a']['closeout_plan']['break_glass_note'] == (
        'Close the forced lane before opening fresh scope.'
    )
    assert awareness['agents']['agent-a']['break_glass_task_ids'] == ['task-a']
    assert awareness['agents']['agent-a']['tail_close_task_ids'] == ['task-a']
    assert awareness['agents']['agent-a']['tail_close_plans'] == [
        {
            'task_id': 'task-a',
            'state': 'break-glass-debt',
            'label': 'break-glass debt',
            'break_glass_note': 'Close the forced lane before opening fresh scope.',
        }
    ]
    assert awareness['agents']['agent-a']['break_glass_overrides'] == [
        {
            'task_id': 'task-a',
            'agent_id': 'agent-a',
            'reasons': ['closeout-debt-override'],
            'force_note': 'Close the forced lane before opening fresh scope.',
        }
    ]
    assert awareness['agents']['agent-a']['inbox'][0]['kind'] == 'break-glass'
    assert awareness['agents']['agent-a']['inbox'][0]['summary'] == (
        'Task task-a is active under break-glass: closeout-debt-override. '
        'Note: Close the forced lane before opening fresh scope.'
    )
    assert 'Agent agent-a is running active break-glass tasks: task-a.' in awareness['warnings']


def test_build_coordination_awareness_keeps_coordination_tasks_in_scope_without_active_lease() -> (
    None
):
    tasks = {
        'task-a': {
            'id': 'task-a',
            'title': 'Task A',
            'status': 'next',
            'context_refs': ['docs/runtime.md'],
            'subject_ids': ['repo.kernel'],
        },
        'task-b': {
            'id': 'task-b',
            'title': 'Task B',
            'status': 'now',
            'responsible_agent_id': 'agent-b',
            'context_refs': ['docs/runtime.md'],
            'subject_ids': ['repo.kernel'],
        },
    }
    leases = {
        'task-b': {
            'task_id': 'task-b',
            'agent': 'agent-b',
            'stale': False,
        }
    }
    events = [
        {
            'type': 'note',
            'agent': 'agent-b',
            'task_id': 'task-a',
            'message': 'Release finished, but sync once more before closure.',
            'ts': '2026-04-21T10:06:00Z',
            'event_id': 'evt-1',
        }
    ]
    coordination = {
        'warnings': [],
        'tasks': {
            'task-a': {
                'foreign_active_overlap_task_ids': ['task-b'],
            },
            'task-b': {
                'foreign_active_overlap_task_ids': ['task-a'],
            },
        },
        'files': {},
    }
    heartbeats = [
        {
            'agent_id': 'agent-a',
            'observed_ts': '2026-04-21T10:00:00Z',
            'age_seconds': 10,
            'coordination_task_ids': ['task-a'],
        },
        {
            'agent_id': 'agent-b',
            'observed_event_id': 'evt-1',
            'observed_ts': '2026-04-21T10:06:00Z',
            'age_seconds': 10,
            'active_task_ids': ['task-b'],
        },
    ]

    awareness = build_coordination_awareness(tasks, leases, events, coordination, heartbeats)

    agent_a = awareness['agents']['agent-a']
    assert agent_a['active_task_ids'] == []
    assert agent_a['coordination_task_ids'] == ['task-a']
    assert agent_a['unread_count'] == 1
    assert agent_a['sync_targets'] == [
        {
            'agent_id': 'agent-b',
            'task_ids': ['task-b'],
            'reasons': ['overlap', 'context', 'subject'],
        }
    ]
    assert agent_a['inbox'][0]['task_id'] == 'task-a'


def test_build_coordination_awareness_links_note_refs_into_task_relations() -> None:
    tasks = {
        'task-a': {
            'id': 'task-a',
            'title': 'Task A',
            'status': 'now',
            'responsible_agent_id': 'agent-a',
            'context_refs': ['docs/a.md'],
        },
        'task-b': {
            'id': 'task-b',
            'title': 'Task B',
            'status': 'next',
            'responsible_agent_id': 'agent-b',
            'context_refs': ['docs/b.md'],
        },
    }
    leases = {}
    events = [
        {
            'type': 'note',
            'agent': 'agent-a',
            'task_id': 'task-a',
            'refs': ['docs/b.md'],
            'message': 'This change depends on the interface note in docs/b.md.',
            'ts': '2026-04-21T10:07:00Z',
            'event_id': 'evt-1',
        }
    ]
    coordination = {'warnings': [], 'tasks': {}, 'files': {}}
    heartbeats = [
        {
            'agent_id': 'agent-a',
            'active_task_ids': ['task-a'],
            'observed_event_id': 'evt-1',
            'observed_ts': '2026-04-21T10:07:00Z',
            'age_seconds': 10,
        },
        {
            'agent_id': 'agent-b',
            'active_task_ids': ['task-b'],
            'observed_ts': '2026-04-21T10:00:00Z',
            'age_seconds': 10,
        },
    ]

    awareness = build_coordination_awareness(tasks, leases, events, coordination, heartbeats)

    agent_b = awareness['agents']['agent-b']
    assert agent_b['sync_targets'] == [
        {
            'agent_id': 'agent-a',
            'task_ids': ['task-a'],
            'reasons': ['note'],
        }
    ]
    assert agent_b['unread_count'] == 1


def test_build_coordination_awareness_creates_context_only_event_sync_targets() -> None:
    tasks = {
        'task-b': {
            'id': 'task-b',
            'title': 'Task B',
            'status': 'now',
            'responsible_agent_id': 'agent-b',
            'context_refs': ['docs/spec.md'],
        }
    }
    leases = {}
    events = [
        {
            'type': 'note',
            'agent': 'agent-b',
            'refs': ['docs/spec.md'],
            'kind': 'context',
            'message': 'The protocol constraint changed in docs/spec.md.',
            'ts': '2026-04-21T10:08:00Z',
            'event_id': 'evt-1',
        }
    ]
    coordination = {'warnings': [], 'tasks': {}, 'files': {}}
    heartbeats = [
        {
            'agent_id': 'agent-a',
            'coordination_context_refs': ['docs/spec.md'],
            'observed_ts': '2026-04-21T10:00:00Z',
            'age_seconds': 10,
        },
        {
            'agent_id': 'agent-b',
            'active_task_ids': ['task-b'],
            'observed_event_id': 'evt-1',
            'observed_ts': '2026-04-21T10:08:00Z',
            'age_seconds': 10,
        },
    ]

    awareness = build_coordination_awareness(tasks, leases, events, coordination, heartbeats)

    agent_a = awareness['agents']['agent-a']
    assert agent_a['coordination_task_ids'] == []
    assert agent_a['unread_count'] == 1
    assert agent_a['sync_targets'] == [
        {
            'agent_id': 'agent-b',
            'task_ids': ['task-b'],
            'reasons': ['context', 'note'],
        }
    ]


def test_build_coordination_awareness_keeps_scope_identity_for_context_only_actions() -> None:
    awareness = build_coordination_awareness(
        {},
        {},
        [
            {
                'type': 'note',
                'agent': 'agent-b',
                'refs': ['docs/spec.md'],
                'kind': 'context',
                'message': 'Protocol contract changed in docs/spec.md.',
                'ts': '2026-04-21T10:08:00Z',
                'event_id': 'evt-1',
            }
        ],
        {'warnings': [], 'tasks': {}, 'files': {}},
        [
            {
                'agent_id': 'agent-a',
                'coordination_context_refs': ['docs/spec.md'],
                'observed_ts': '2026-04-21T10:00:00Z',
                'age_seconds': 10,
            },
            {
                'agent_id': 'agent-b',
                'observed_event_id': 'evt-1',
                'observed_ts': '2026-04-21T10:08:00Z',
                'age_seconds': 10,
            },
        ],
    )

    assert awareness['agents']['agent-a']['sync_targets'] == [
        {
            'agent_id': 'agent-b',
            'task_ids': [],
            'context_refs': ['docs/spec.md'],
            'reasons': ['context', 'note'],
        }
    ]
    assert awareness['sync_edges'] == [
        {
            'agent_ids': ['agent-a', 'agent-b'],
            'task_ids': [],
            'context_refs': ['docs/spec.md'],
            'reasons': ['context', 'note'],
            'direction': 'mutual',
            'pending_observation_gaps': 1,
            'pending_observation_agent_ids': ['agent-a'],
            'pending_observation_gap_counts': {'agent-a': 1},
            'observation_gap_state': 'pending',
        }
    ]
    assert awareness['coordination_actions'] == [
        {
            'agent_ids': ['agent-a', 'agent-b'],
            'task_ids': [],
            'context_refs': ['docs/spec.md'],
            'reasons': ['context', 'note'],
            'direction': 'mutual',
            'pending_observation_gaps': 1,
            'pending_observation_agent_ids': ['agent-a'],
            'observation_gap_state': 'pending',
            'kind': 'pending-observation-gap',
            'severity': 'action',
        }
    ]
