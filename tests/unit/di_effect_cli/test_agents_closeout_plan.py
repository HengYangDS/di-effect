"""Tests continuity-derived closeout plan projections."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_cli.agents.state.analysis.closeout_plan import resolve_task_closeout_plan
from di_effect_contracts.repo.transitions.capsule.build import build_transition_capsule
from tests._json import write_json_mapping_file
from tests.unit.di_effect_cli._control_plane import make_agents_paths
from tests.unit.di_effect_cli._control_plane import make_control_plane_snapshot

# ============================================================================
# Tests
# ============================================================================


def test_resolve_task_closeout_plan_reads_handoff_json_gap_contract(tmp_path):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    paths.handoffs_dir.mkdir(parents=True, exist_ok=True)
    write_json_mapping_file(
        paths.handoffs_dir / 't1.json',
        {
            'task_id': 't1',
            'agent_id': 'agent-1',
            'status': 'next',
            'task_branch': 'task/t1',
            'execution_id': 'exec-1',
            'execution_disposition': 'handoff',
            'next_action': 'Close the proof pack.',
            'spec_refs': ['openspec/changes/kernel-convergence/proposal.md'],
            'transition_capsule': {
                'subject_kind': 'task',
                'subject_id': 't1',
                'execution_id': 'exec-1',
                'execution_disposition': 'handoff',
                'next_action': 'Close the proof pack.',
                'spec_refs': ['openspec/changes/kernel-convergence/proposal.md'],
            },
        },
        indent=2,
    )
    snapshot = make_control_plane_snapshot(
        paths,
        tasks={
            't1': {
                'id': 't1',
                'status': 'next',
                'responsible_agent_id': 'agent-1',
                'handoff_json_ref': 'agents/handoffs/t1.json',
            }
        },
    )

    plan = resolve_task_closeout_plan(snapshot, task_id='t1', agent_id='agent-1')

    assert plan['state'] == 'closeout-gap'
    assert plan['label'] == 'closeout residue'
    assert plan['handoff_ready'] is True
    assert plan['closeout_ready'] is False
    assert plan['handoff_json_ref'] == 'agents/handoffs/t1.json'
    assert plan['next_action'] == 'Close the proof pack.'
    assert plan['priority_kinds'] == ['closeout-gap']
    assert plan['recovery_commands'] == ['di-effect test run --kernel-convergence-close-first']
    assert plan['proof_commands'] == ['di-effect test run --kernel-convergence-close-first']
    assert plan['closeout_commands'] == [
        'di-effect repo task-branch closeout task/t1 [--delete]'
    ]
    assert plan['closeout_gap_fields'] == [
        'owner_surface',
        'proof_closure',
        'file_manifest',
    ]


def test_resolve_task_closeout_plan_combines_break_glass_and_ready_handoff(tmp_path):
    paths = make_agents_paths(Path(tmp_path), include_execution_store=True)
    snapshot = make_control_plane_snapshot(
        paths,
        tasks={
            't1': {
                'id': 't1',
                'status': 'now',
                'responsible_agent_id': 'agent-1',
                'handoff_json_ref': 'agents/handoffs/t1.json',
                'transition_capsule': build_transition_capsule(
                    subject_kind='task',
                    subject_id='t1',
                    execution_id='exec-1',
                    execution_disposition='handoff',
                    next_action='Run targeted gates.',
                    spec_refs=['openspec/changes/kernel-convergence/proposal.md'],
                    recovery_commands=['python -m pytest tests/unit/di_effect_cli/test_agents_task_handoff.py'],
                    owner_surface='packages/di-effect-cli/**',
                    proof_closure='tests.unit.di_effect_cli.test_agents_task_handoff',
                    integration_destination='dev',
                    projection_policy='source-before-projection',
                    rollback_boundary='branch:task/t1',
                    file_manifest=['packages/di-effect-cli/src/di_effect_cli/agents/commands/tasking/handoffs.py'],
                    proof_commands=['python -m pytest tests/unit/di_effect_cli/test_agents_task_handoff.py'],
                    closeout_commands=['di-effect repo task-branch closeout task/t1 [--delete]'],
                ),
            }
        },
        leases={
            't1': {
                'task_id': 't1',
                'agent': 'agent-1',
                'stale': False,
                'forced': True,
                'force_override_reasons': ['closeout-debt-override'],
                'force_note': 'Forced reclaim while the prior closeout stalled.',
            }
        },
    )

    plan = resolve_task_closeout_plan(snapshot, task_id='t1', agent_id='agent-1')

    assert plan['state'] == 'tail-close-debt'
    assert plan['label'] == 'tail-close debt'
    assert plan['closeout_ready'] is True
    assert plan['priority_kinds'] == ['break-glass']
    assert plan['break_glass_active'] is True
    assert plan['break_glass_reasons'] == ['closeout-debt-override']
    assert plan['break_glass_note'] == 'Forced reclaim while the prior closeout stalled.'
    assert plan['proof_commands'] == [
        'python -m pytest tests/unit/di_effect_cli/test_agents_task_handoff.py'
    ]
    assert plan['closeout_commands'] == [
        'di-effect repo task-branch closeout task/t1 [--delete]'
    ]


def test_resolve_task_closeout_plan_derives_kernel_convergence_close_first_defaults(tmp_path):
    paths = make_agents_paths(Path(tmp_path), include_execution_store=True)
    paths.handoffs_dir.mkdir(parents=True, exist_ok=True)
    write_json_mapping_file(
        paths.handoffs_dir / 'kernel-convergence.json',
        {
            'task_id': 'kernel-convergence',
            'agent_id': 'agent-1',
            'status': 'next',
            'task_branch': 'task/kernel-convergence',
            'execution_id': 'exec-1',
            'execution_disposition': 'handoff',
            'next_action': 'Close the proof pack.',
            'transition_capsule': {
                'subject_kind': 'task',
                'subject_id': 'kernel-convergence',
                'execution_id': 'exec-1',
                'execution_disposition': 'handoff',
                'checkout_branch': 'task/kernel-convergence',
                'next_action': 'Close the proof pack.',
            },
        },
        indent=2,
    )
    snapshot = make_control_plane_snapshot(
        paths,
        tasks={
            'kernel-convergence': {
                'id': 'kernel-convergence',
                'status': 'next',
                'responsible_agent_id': 'agent-1',
                'task_branch': 'task/kernel-convergence',
                'handoff_json_ref': 'agents/handoffs/kernel-convergence.json',
                'context_refs': ['openspec/changes/kernel-convergence/proposal.md'],
                'files': [
                    'packages/di-effect-cli/src/di_effect_cli/agents/commands/tasking/handoffs.py'
                ],
                'transitions': [
                    {
                        'owner_surfaces': ['packages/di-effect-cli/**'],
                        'proof_set_ids': [
                            'tests.unit.di_effect_cli.test_agents_kernel_convergence_drill'
                        ],
                    }
                ],
            }
        },
    )

    plan = resolve_task_closeout_plan(
        snapshot,
        task_id='kernel-convergence',
        agent_id='agent-1',
    )

    assert plan['state'] == 'handoff-ready'
    assert plan['closeout_ready'] is True
    assert plan['owner_surface'] == 'packages/di-effect-cli/**'
    assert (
        plan['proof_closure']
        == 'tests.unit.di_effect_cli.test_agents_kernel_convergence_drill'
    )
    assert plan['integration_destination'] == 'dev'
    assert plan['projection_policy'] == 'source-before-projection'
    assert plan['rollback_boundary'] == 'branch:task/kernel-convergence'
    assert plan['spec_refs'] == ['openspec/changes/kernel-convergence/proposal.md']
    assert plan['file_manifest'] == [
        'packages/di-effect-cli/src/di_effect_cli/agents/commands/tasking/handoffs.py'
    ]
    assert plan['recovery_commands'] == ['di-effect test run --kernel-convergence-close-first']
    assert plan['proof_commands'] == ['di-effect test run --kernel-convergence-close-first']
    assert plan['closeout_commands'] == [
        'di-effect repo task-branch closeout task/kernel-convergence [--delete]'
    ]
    assert plan['closeout_gap_fields'] == []
