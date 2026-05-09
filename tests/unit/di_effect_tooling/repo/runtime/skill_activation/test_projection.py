"""Tests for skill-activation projection helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.runtime.skill_activation.views.projection as module

# ============================================================================
# Tests
# ============================================================================


def test_activation_control_plane_fields_project_activation_obligations() -> None:
    payload = {
        'active_skill_names': ['kernel-convergence', 'kernel-convergence'],
        'activation_obligations': {
            'pre_reads': ['rules/agents/agents.md'],
            'during_rules': ['keep agents aligned'],
            'post_checks': ['pytest'],
            'broadcast_targets': ['build'],
            'closure_artifacts': ['validation evidence'],
        },
        'summary': {
            'skill_count': 1,
            'unmatched_path_count': 0,
        },
    }

    fields = module.activation_control_plane_fields(
        payload,
        activation_source='governance_facts_manifest',
    )

    assert fields == {
        'active_skill_names': ['kernel-convergence'],
        'activation_obligations': {
            'pre_reads': ['rules/agents/agents.md'],
            'during_rules': ['keep agents aligned'],
            'post_checks': ['pytest'],
            'broadcast_targets': ['build'],
            'closure_artifacts': ['validation evidence'],
        },
        'activation_skill_count': 1,
        'activation_unmatched_path_count': 0,
        'activation_pre_read_count': 1,
        'activation_during_rule_count': 1,
        'activation_post_check_count': 1,
        'activation_broadcast_target_count': 1,
        'activation_closure_artifact_count': 1,
        'activation_source': 'governance_facts_manifest',
    }


def test_activation_skill_names_fall_back_without_skill_rows() -> None:
    assert module.activation_skill_names(
        {'active_skill_names': ['kernel-convergence', 'shared-memory', 'kernel-convergence']}
    ) == ('kernel-convergence', 'shared-memory')


def test_activation_skill_obligations_project_payload_obligations() -> None:
    assert module.activation_skill_obligations(
        {'activation_obligations': {'post_checks': ['pytest', 'pytest']}}
    ) == {
        'pre_reads': [],
        'during_rules': [],
        'post_checks': ['pytest'],
        'broadcast_targets': [],
        'closure_artifacts': [],
    }


def test_activation_control_plane_present_detects_obligations_without_skills() -> None:
    assert module.activation_control_plane_present(
        {
            'activation_obligations': {
                'post_checks': ['pytest'],
            }
        }
    )
    assert module.activation_control_plane_present({'activation_source': 'manifest'})
    assert module.activation_control_plane_present({}) is False


def test_clear_activation_control_plane_fields_removes_projection_residue() -> None:
    payload = {
        'active_skill_names': ['kernel-convergence'],
        'activation_obligations': {'post_checks': ['pytest']},
        'activation_skill_count': 1,
        'activation_unmatched_path_count': 0,
        'activation_pre_read_count': 0,
        'activation_during_rule_count': 0,
        'activation_post_check_count': 1,
        'activation_broadcast_target_count': 0,
        'activation_closure_artifact_count': 0,
        'activation_source': 'governance_facts_manifest',
        'keep': 'value',
    }

    module.clear_activation_control_plane_fields(payload)

    assert payload == {'keep': 'value'}
