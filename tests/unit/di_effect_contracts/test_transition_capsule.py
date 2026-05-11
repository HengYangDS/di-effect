"""Tests for ``di_effect_contracts.repo.transitions.capsule``."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.transitions.capsule.build import build_transition_capsule
from di_effect_contracts.repo.transitions.capsule.normalization import (
    handoff_locator_fields_present,
)
from di_effect_contracts.repo.transitions.capsule.normalization import (
    normalize_transition_capsule_patch,
)
from di_effect_contracts.repo.transitions.capsule.normalization import (
    normalize_transition_capsule_snapshot,
)
from di_effect_contracts.repo.transitions.capsule.normalization import resolve_handoff_json_ref
from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_handoff_json_ref_fields,
)
from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_transition_capsule_snapshot,
)
from di_effect_contracts.repo.transitions.capsule.queries import transition_capsule_closeout_gaps
from di_effect_contracts.repo.transitions.capsule.queries import transition_capsule_closeout_ready
from di_effect_contracts.repo.transitions.capsule.queries import transition_capsule_has_handoff
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_normalize_transition_capsule_patch_deduplicates_and_strips_list_tokens() -> None:
    assert normalize_transition_capsule_patch({'blockers': [' task-1 ', '', 'task-1']}) == {
        'blockers': ['task-1']
    }
    assert normalize_transition_capsule_patch({'recovery_commands': 'task-1, stage-a, task-1'}) == {
        'recovery_commands': [
            'task-1',
            'stage-a',
        ]
    }


def test_normalize_transition_capsule_snapshot_provides_defaults() -> None:
    payload = normalize_transition_capsule_snapshot({})

    assert payload == {
        'updated': '',
        'actor_id': '',
        'branch': '',
        'subject_kind': '',
        'subject_id': '',
        'status': '',
        'task_branch': '',
        'execution_id': '',
        'execution_disposition': '',
        'checkout_root': '',
        'checkout_branch': '',
        'checkout_kind': '',
        'primary_root': '',
        'primary_expected_branch': '',
        'expected_checkout_root': '',
        'last_step': '',
        'next_action': '',
        'rollback_hint': '',
        'owner_surface': '',
        'proof_closure': '',
        'integration_destination': '',
        'projection_policy': '',
        'rollback_boundary': '',
        'blockers': [],
        'work_items': [],
        'in_progress': [],
        'spec_refs': [],
        'evidence_refs': [],
        'recovery_commands': [],
        'file_manifest': [],
        'proof_commands': [],
        'closeout_commands': [],
    }


def test_normalize_transition_capsule_patch_reads_nested_capsule_and_namespace() -> None:
    mapping = normalize_transition_capsule_patch(
        {
            'transition_capsule': {
                'actor_id': 'agent-1',
                'subject_kind': 'task',
                'blockers': 'blocked-a, blocked-b',
            }
        }
    )
    namespace = normalize_transition_capsule_patch(
        TestNamespace(
            transition_capsule={
                'execution_id': 'exec-1',
                'spec_refs': ['openspec/spec.md'],
            }
        )
    )

    assert mapping == {
        'actor_id': 'agent-1',
        'subject_kind': 'task',
        'blockers': ['blocked-a', 'blocked-b'],
    }
    assert namespace == {
        'execution_id': 'exec-1',
        'spec_refs': ['openspec/spec.md'],
    }


def test_build_transition_capsule_falls_back_to_next_action_command() -> None:
    payload = build_transition_capsule(
        actor_id='agent-1',
        subject_kind='task',
        subject_id='task-1',
        next_action='python -m pytest tests/unit',
    )

    assert payload['actor_id'] == 'agent-1'
    assert payload['subject_kind'] == 'task'
    assert payload['subject_id'] == 'task-1'
    assert payload['recovery_commands'] == ['python -m pytest tests/unit']


def test_transition_capsule_closeout_helpers_require_complete_contract() -> None:
    payload = build_transition_capsule(
        subject_kind='task',
        subject_id='task-1',
        next_action='run targeted proof',
        spec_refs=['openspec/changes/kernel-convergence/proposal.md'],
        owner_surface='packages/di-effect-cli/**',
        proof_closure='tests.unit.di_effect_cli.test_control_plane_task_handoff',
        integration_destination='dev',
        projection_policy='source-before-projection',
        rollback_boundary='branch:task/task-1',
        file_manifest=[
            'packages/di-effect-cli/src/di_effect_cli/control_plane/commands/tasking/handoffs.py'
        ],
        proof_commands=['pytest tests/unit/di_effect_cli/test_control_plane_task_handoff.py'],
        closeout_commands=['di-effect repo task-branch closeout task/task-1 [--delete]'],
    )

    assert transition_capsule_closeout_ready(payload) is True
    assert transition_capsule_closeout_gaps(payload) == []


def test_transition_capsule_closeout_gaps_report_missing_contract_fields() -> None:
    gaps = transition_capsule_closeout_gaps(
        {
            'transition_capsule': {
                'subject_kind': 'task',
                'subject_id': 'task-1',
                'next_action': 'resume',
            }
        }
    )

    assert gaps == [
        'spec_refs',
        'owner_surface',
        'proof_closure',
        'integration_destination',
        'projection_policy',
        'rollback_boundary',
        'file_manifest',
        'proof_commands',
        'closeout_commands',
    ]


def test_handoff_locator_fields_present_reads_only_canonical_locator_fields() -> None:
    assert handoff_locator_fields_present({'handoff_json_ref': ''}) is True
    assert handoff_locator_fields_present(
        {'payload': {'handoff_json_ref': 'control_plane/handoffs/task-1.json'}}
    )
    assert handoff_locator_fields_present(
        TestNamespace(handoff_json_ref='control_plane/handoffs/task-1.json')
    )
    assert (
        handoff_locator_fields_present({'transition_capsule': {'handoff_json_ref': 'ignored'}})
        is False
    )
    assert handoff_locator_fields_present({}) is False


def test_resolve_handoff_json_ref_prefers_explicit_json_and_ignores_non_json_refs() -> None:
    assert resolve_handoff_json_ref(
        'control_plane/handoffs/task-1.json', 'control_plane/handoffs/task-2.txt'
    ) == ('control_plane/handoffs/task-1.json')
    assert resolve_handoff_json_ref('', 'control_plane/handoffs/task-2.txt') == ''
    assert resolve_handoff_json_ref(
        '', 'control_plane/handoffs/task-2.txt', 'control_plane/handoffs/task-3.json'
    ) == ('control_plane/handoffs/task-3.json')
    assert resolve_handoff_json_ref('', '') == ''


def test_resolve_handoff_json_ref_fields_preserves_explicit_precedence_and_derived_fallback() -> (
    None
):
    assert (
        resolve_handoff_json_ref_fields(
            {'handoff_json_ref': 'control_plane/handoffs/task-2.json'},
            derived='control_plane/handoffs/task-3.json',
        )
        == 'control_plane/handoffs/task-2.json'
    )
    assert (
        resolve_handoff_json_ref_fields({}, {}, derived='control_plane/handoffs/task-3.json')
        == 'control_plane/handoffs/task-3.json'
    )


def test_resolve_transition_capsule_snapshot_reads_task_execution_shape() -> None:
    payload = resolve_transition_capsule_snapshot(
        {
            'task_id': 'task-1',
            'agent_id': 'agent-1',
            'status': 'now',
            'task_branch': 'task/task-1',
            'checkout_branch': 'task/task-1',
            'execution_id': 'exec-1',
            'execution_disposition': 'handoff',
            'last_step': 'implemented',
            'next_action': 'run tests',
            'blockers': ['none'],
            'spec_refs': ['openspec/spec.md'],
            'evidence_refs': ['var/evidence/demo.txt'],
            'rollback_hint': 'reclaim and resume',
        }
    )

    assert payload['actor_id'] == 'agent-1'
    assert payload['branch'] == 'task/task-1'
    assert payload['subject_kind'] == 'task'
    assert payload['subject_id'] == 'task-1'
    assert payload['execution_id'] == 'exec-1'
    assert payload['recovery_commands'] == ['run tests']


def test_resolve_transition_capsule_snapshot_requires_canonical_continuity_fields() -> None:
    payload = resolve_transition_capsule_snapshot(
        {
            'task_id': 'task-1',
            'agent_id': 'agent-1',
            'execution_id': 'exec-1',
        }
    )

    assert payload['subject_kind'] == 'task'
    assert payload['subject_id'] == 'task-1'
    assert payload['updated'] == ''
    assert payload['next_action'] == ''
    assert payload['recovery_commands'] == []


def test_resolve_transition_capsule_snapshot_reads_checkpoint_shape() -> None:
    payload = resolve_transition_capsule_snapshot(
        {
            'checkpoint_id': 'ck-01',
            'metadata': {
                'timestamp': '2026-03-08T12:00:00Z',
                'owner': 'owner-a',
                'branch': 'task/test',
                'stage': 'provider_readiness',
                'status': 'green',
            },
            'work_ledger': {
                'work_items': ['item-1'],
                'in_progress': ['item-1'],
                'blocked': ['item-2'],
                'next_action': 'resume rollout',
                'recovery_commands': ['di-effect policy run --mode fast --working-tree-scope'],
            },
            'spec_ledger': {'touched_refs': ['openspec/specs/provider-boundaries/spec.md']},
            'validation_ledger': {'evidence_refs': ['var/evidence/test.log']},
        }
    )

    assert payload['updated'] == '2026-03-08T12:00:00Z'
    assert payload['actor_id'] == 'owner-a'
    assert payload['branch'] == 'task/test'
    assert payload['subject_kind'] == 'stage'
    assert payload['subject_id'] == 'provider_readiness'
    assert payload['work_items'] == ['item-1']
    assert payload['recovery_commands'] == ['di-effect policy run --mode fast --working-tree-scope']


def test_resolve_transition_capsule_snapshot_prefers_explicit_capsule_over_retired_fields() -> None:
    payload = resolve_transition_capsule_snapshot(
        {
            'task_id': 'task-retired',
            'agent_id': 'agent-retired',
            'next_action': 'retired next action',
            'transition_capsule': {
                'actor_id': 'agent-explicit',
                'subject_kind': 'task',
                'subject_id': 'task-explicit',
                'next_action': 'explicit next action',
                'recovery_commands': ['explicit command'],
            },
        }
    )

    assert payload['actor_id'] == 'agent-explicit'
    assert payload['subject_id'] == 'task-explicit'
    assert payload['next_action'] == 'explicit next action'
    assert payload['recovery_commands'] == ['explicit command']


def test_transition_capsule_has_handoff_reads_canonical_ref_and_capsule_next_action() -> None:
    assert (
        transition_capsule_has_handoff({'handoff_json_ref': 'control_plane/handoffs/task-1.json'})
        is True
    )
    assert (
        transition_capsule_has_handoff(
            {
                'transition_capsule': {
                    'subject_kind': 'task',
                    'subject_id': 'task-1',
                    'next_action': 'Resume from capsule.',
                }
            }
        )
        is True
    )
    assert transition_capsule_has_handoff({'transition_capsule': {'subject_id': 'task-1'}}) is False
