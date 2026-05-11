"""Tests for repo.agent_coordination pulse serialization."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.control_plane.runtime.coordination as mod
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_emit_agent_pulse_writes_subject_ids(tmp_path: Path) -> None:
    path = mod.emit_agent_pulse(
        'agent-1',
        stage='proof',
        subject_ids=['repo.kernel'],
        metadata={'mode': 'test'},
        root=tmp_path,
    )

    payload = load_json_mapping_file(path)

    assert payload['agent_id'] == 'agent-1'
    assert payload['stage'] == 'proof'
    assert payload['subject_ids'] == ['repo.kernel']
    assert payload['metadata'] == {'mode': 'test'}
    assert 'claim_ids' not in payload


def test_emit_agent_pulse_canonicalizes_governance_authority_metadata(tmp_path: Path) -> None:
    path = mod.emit_agent_pulse(
        'agent-1',
        stage='proof',
        metadata={
            'changed_input_manifest': 'var/tmp/changed.txt',
            'governance_facts_manifest': 'var/tmp/governance.json',
        },
        root=tmp_path,
    )

    payload = load_json_mapping_file(path)

    assert payload['metadata'] == {
        'changed_scope_authority': 'governance_facts',
        'governance_facts_manifest': 'var/tmp/governance.json',
    }


def test_emit_agent_pulse_strips_retired_changed_manifest_metadata_without_governance(
    tmp_path: Path,
) -> None:
    path = mod.emit_agent_pulse(
        'agent-1',
        stage='proof',
        metadata={
            'changed_input_manifest': 'var/tmp/changed.txt',
            'mode': 'test',
        },
        root=tmp_path,
    )

    payload = load_json_mapping_file(path)

    assert payload['metadata'] == {
        'mode': 'test',
    }


def test_emit_agent_pulse_normalizes_activation_metadata(tmp_path: Path) -> None:
    path = mod.emit_agent_pulse(
        'agent-1',
        stage='proof',
        metadata={
            'active_skill_names': ['kernel-convergence'],
            'activation_obligations': {
                'during_rules': ['keep agents aligned'],
                'post_checks': ['pytest'],
            },
        },
        root=tmp_path,
    )

    payload = load_json_mapping_file(path)

    assert payload['metadata'] == {
        'active_skill_names': ['kernel-convergence'],
        'activation_obligations': {
            'pre_reads': [],
            'during_rules': ['keep agents aligned'],
            'post_checks': ['pytest'],
            'broadcast_targets': [],
            'closure_artifacts': [],
        },
        'activation_skill_count': 1,
        'activation_unmatched_path_count': 0,
        'activation_pre_read_count': 0,
        'activation_during_rule_count': 1,
        'activation_post_check_count': 1,
        'activation_broadcast_target_count': 0,
        'activation_closure_artifact_count': 0,
    }


def test_emit_agent_pulse_strips_stale_activation_metadata_without_facts(tmp_path: Path) -> None:
    path = mod.emit_agent_pulse(
        'agent-1',
        stage='proof',
        metadata={
            'mode': 'test',
            'activation_skill_count': 3,
            'activation_post_check_count': 2,
        },
        root=tmp_path,
    )

    payload = load_json_mapping_file(path)

    assert payload['metadata'] == {'mode': 'test'}


def test_list_active_pulses_reads_subject_ids(tmp_path: Path) -> None:
    pulse_path = tmp_path / mod.PULSE_DIR_REL / 'agent-1.json'
    write_json_mapping_file(
        pulse_path,
        {
            'agent_id': 'agent-1',
            'pid': 123,
            'stage': 'proof',
            'timestamp': 1_713_000_000,
            'subject_ids': ['repo.kernel'],
            'metadata': {'mode': 'test'},
        },
        ensure_parent=True,
    )

    pulses = mod.list_active_pulses(root=tmp_path)

    assert len(pulses) == 1
    assert pulses[0].agent_id == 'agent-1'
    assert pulses[0].subject_ids == ['repo.kernel']
    assert pulses[0].metadata == {'mode': 'test'}
