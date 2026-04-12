"""Tests for ``di_effect_contracts.repo.transition_capsule``."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from di_effect_contracts.repo.transition_capsule import build_transition_capsule
from di_effect_contracts.repo.transition_capsule import handoff_json_ref_from_markdown_ref
from di_effect_contracts.repo.transition_capsule import handoff_locator_fields_present
from di_effect_contracts.repo.transition_capsule import normalize_transition_capsule_patch
from di_effect_contracts.repo.transition_capsule import normalize_transition_capsule_snapshot
from di_effect_contracts.repo.transition_capsule import normalize_transition_capsule_tokens
from di_effect_contracts.repo.transition_capsule import resolve_handoff_json_ref
from di_effect_contracts.repo.transition_capsule import resolve_handoff_json_ref_fields
from di_effect_contracts.repo.transition_capsule import resolve_transition_capsule_snapshot
from di_effect_contracts.repo.transition_capsule import transition_capsule_has_handoff

# ============================================================================
# Tests
# ============================================================================


def test_normalize_transition_capsule_tokens_deduplicates_and_strips():
    assert normalize_transition_capsule_tokens([' task-1 ', '', 'task-1']) == ['task-1']
    assert normalize_transition_capsule_tokens('task-1, stage-a, task-1') == [
        'task-1',
        'stage-a',
    ]


def test_normalize_transition_capsule_snapshot_provides_defaults():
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
        'blockers': [],
        'work_items': [],
        'in_progress': [],
        'spec_refs': [],
        'evidence_refs': [],
        'recovery_commands': [],
    }


def test_normalize_transition_capsule_patch_reads_nested_capsule_and_namespace():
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
        SimpleNamespace(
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


def test_build_transition_capsule_falls_back_to_next_action_command():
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


def test_handoff_json_ref_from_markdown_ref_pairs_legacy_markdown_with_json():
    assert handoff_json_ref_from_markdown_ref('agents/handoffs/task-1.md') == (
        'agents/handoffs/task-1.json'
    )
    assert handoff_json_ref_from_markdown_ref('agents/handoffs/task-1.txt') == ''
    assert handoff_json_ref_from_markdown_ref('') == ''


def test_handoff_locator_fields_present_reads_direct_and_payload_fields():
    assert handoff_locator_fields_present({'handoff_json_ref': ''}) is True
    assert handoff_locator_fields_present({'payload': {'handoff_ref': 'agents/handoffs/task-1.md'}})
    assert handoff_locator_fields_present(SimpleNamespace(handoff_ref='agents/handoffs/task-1.md'))
<<<<<<< HEAD
    assert handoff_locator_fields_present({'transition_capsule': {'handoff_ref': 'ignored'}}) is False
||||||| cdf0a5b61
=======
    assert (
        handoff_locator_fields_present({'transition_capsule': {'handoff_ref': 'ignored'}}) is False
    )
>>>>>>> dev
    assert handoff_locator_fields_present({}) is False


def test_resolve_handoff_json_ref_prefers_explicit_value_and_backfills_legacy_markdown():
    assert resolve_handoff_json_ref('agents/handoffs/task-1.json', 'agents/handoffs/task-2.md') == (
        'agents/handoffs/task-1.json'
    )
    assert resolve_handoff_json_ref('', 'agents/handoffs/task-2.md') == (
        'agents/handoffs/task-2.json'
    )
    assert resolve_handoff_json_ref('', '') == ''


def test_resolve_handoff_json_ref_fields_preserves_cross_source_precedence():
    assert (
        resolve_handoff_json_ref_fields(
            {'handoff_ref': 'agents/handoffs/task-1.md'},
            {'handoff_json_ref': 'agents/handoffs/task-2.json'},
            derived='agents/handoffs/task-3.json',
        )
        == 'agents/handoffs/task-2.json'
    )
    assert (
        resolve_handoff_json_ref_fields(
            {'handoff_ref': 'agents/handoffs/task-1.md'},
            {},
            derived='agents/handoffs/task-3.json',
        )
        == 'agents/handoffs/task-1.json'
    )


def test_resolve_transition_capsule_snapshot_backfills_legacy_task_handoff_shape():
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


def test_resolve_transition_capsule_snapshot_backfills_legacy_handoff_mirror_fields():
    payload = resolve_transition_capsule_snapshot(
        {
            'task_id': 'task-1',
            'agent_id': 'agent-1',
            'execution_id': 'exec-1',
            'handoff_updated': '2026-03-01T02:00:00Z',
            'handoff_next_action': 'resume from legacy mirrors',
        }
    )

    assert payload['subject_kind'] == 'task'
    assert payload['subject_id'] == 'task-1'
    assert payload['updated'] == '2026-03-01T02:00:00Z'
    assert payload['next_action'] == 'resume from legacy mirrors'
    assert payload['recovery_commands'] == ['resume from legacy mirrors']


def test_resolve_transition_capsule_snapshot_backfills_legacy_checkpoint_shape():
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
                'recovery_commands': ['python -m scripts.run.run_policy --mode fast'],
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
    assert payload['recovery_commands'] == ['python -m scripts.run.run_policy --mode fast']


def test_resolve_transition_capsule_snapshot_prefers_explicit_capsule_over_legacy_fields():
    payload = resolve_transition_capsule_snapshot(
        {
            'task_id': 'task-legacy',
            'agent_id': 'agent-legacy',
            'next_action': 'legacy next action',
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


def test_transition_capsule_has_handoff_reads_refs_and_capsule_next_action():
    assert transition_capsule_has_handoff({'handoff_ref': 'agents/handoffs/task-1.md'}) is True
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
