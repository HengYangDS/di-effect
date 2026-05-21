"""Tests for skill-activation authority owners."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.process.control_plane_env as control_plane_env
import di_effect_tooling.repo.runtime.changed_scope.governance_facts.manifest as governance_facts_manifest
import di_effect_tooling.repo.runtime.skill_activation.model.payload as payload_module
import di_effect_tooling.repo.runtime.skill_activation.policy.authority as module
from di_effect_core.result.outcomes import Failure
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_resolve_activation_payload_for_scope_prefers_matching_manifest(
    tmp_path: Path,
    write_skill: object,
    write_policy: object,
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    write_policy(tmp_path)
    payload, manifest_rel = payload_module.materialize_activation_manifest(
        tmp_path,
        paths=['packages/demo.py'],
        output_path='var/tools/autonomy/cache/active-skills.json',
    )

    loaded, source = module.resolve_activation_payload_for_scope(
        tmp_path,
        paths=['packages/demo.py'],
        env={control_plane_env.ACTIVE_SKILL_MANIFEST_ENV: manifest_rel},
    )

    assert source == 'manifest'
    assert loaded == payload


def test_resolve_activation_payload_for_scope_recomputes_when_manifest_scope_drifts(
    tmp_path: Path,
    write_skill: object,
    write_policy: object,
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    write_policy(tmp_path)
    payload_module.materialize_activation_manifest(
        tmp_path,
        paths=['packages/demo.py'],
        output_path='var/tools/autonomy/cache/active-skills.json',
    )

    loaded, source = module.resolve_activation_payload_for_scope(
        tmp_path,
        paths=['docs/guide.md'],
        env={
            control_plane_env.ACTIVE_SKILL_MANIFEST_ENV: (
                'var/tools/autonomy/cache/active-skills.json'
            )
        },
    )

    assert source == 'resolved_paths'
    assert loaded['skills'][0]['name'] == 'di-effect-knowledge-surface-governance'


def test_resolve_activation_payload_for_scope_fails_when_governance_facts_authority_is_required(
    tmp_path: Path,
    write_skill: object,
    write_policy: object,
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    write_policy(tmp_path)

    with pytest.raises(RuntimeError, match='governance-facts authority is required'):
        module.resolve_activation_payload_for_scope(
            tmp_path,
            paths=['packages/demo.py'],
            env={
                control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: (
                    control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY
                )
            },
        )


def test_resolve_activation_payload_for_scope_result_fails_closed_when_authority_is_required(
    tmp_path: Path,
    write_skill: object,
    write_policy: object,
    skill_activation_event_recorder: object,
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    write_policy(tmp_path)

    result = module.resolve_activation_payload_for_scope_result(
        tmp_path,
        paths=['packages/demo.py'],
        env={
            control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: (
                control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY
            )
        },
    )

    assert isinstance(result, Failure)
    assert str(result.error).startswith('governance-facts authority is required')
    assert len(skill_activation_event_recorder.events) == 1
    event = skill_activation_event_recorder.events[0]
    assert event.name == 'tooling.skill_activation.authority.evaluated'
    assert event.severity == 'error'
    assert event.payload['outcome'] == 'failure'
    assert event.payload['authority_required'] is True
    assert event.payload['error_type'] == 'RuntimeError'
    assert event.payload['paths'] == ['packages/demo.py']
    assert event.context['lane'] == 'repo.runtime.skill_activation'
    assert event.context['owner'] == 'authority'
    assert event.context['correlation_id'] == 'skill_activation.authority:packages/demo.py'
    assert str(event.context['scope_id']).strip()


def test_resolve_activation_payload_for_scope_fails_when_governance_facts_scope_drifts(
    tmp_path: Path,
    write_skill: object,
    write_policy: object,
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    write_policy(tmp_path)
    activation_payload = payload_module.resolve_activation_payload(
        tmp_path,
        paths=['packages/demo.py'],
    )
    _, governance_manifest_rel = governance_facts_manifest.materialize_governance_facts_manifest(
        tmp_path,
        paths=['packages/demo.py'],
        activation_payload=activation_payload,
        output_path='var/tools/autonomy/cache/governance-facts.json',
    )

    with pytest.raises(
        RuntimeError,
        match=(
            'governance-facts authority is required for activation scope resolution but '
            'var/tools/autonomy/cache/governance-facts.json covers packages/demo.py instead '
            'of docs/guide.md'
        ),
    ):
        module.resolve_activation_payload_for_scope(
            tmp_path,
            paths=['docs/guide.md'],
            env={
                control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: governance_manifest_rel,
                control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: (
                    control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY
                ),
            },
        )


def test_resolve_activation_payload_for_scope_prefers_governance_facts_manifest(
    tmp_path: Path,
    write_skill: object,
    write_policy: object,
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    write_policy(tmp_path)
    activation_payload = payload_module.resolve_activation_payload(
        tmp_path,
        paths=['packages/demo.py'],
    )
    _, governance_manifest_rel = governance_facts_manifest.materialize_governance_facts_manifest(
        tmp_path,
        paths=['packages/demo.py'],
        activation_payload=activation_payload,
        output_path='var/tools/autonomy/cache/governance-facts.json',
    )

    loaded, source = module.resolve_activation_payload_for_scope(
        tmp_path,
        paths=['packages/demo.py'],
        env={control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: governance_manifest_rel},
    )

    assert source == 'governance_facts_manifest'
    assert loaded == activation_payload


def test_resolve_activation_payload_for_scope_result_prefers_governance_facts_manifest(
    tmp_path: Path,
    write_skill: object,
    write_policy: object,
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    write_policy(tmp_path)
    activation_payload = payload_module.resolve_activation_payload(
        tmp_path,
        paths=['packages/demo.py'],
    )
    _, governance_manifest_rel = governance_facts_manifest.materialize_governance_facts_manifest(
        tmp_path,
        paths=['packages/demo.py'],
        activation_payload=activation_payload,
        output_path='var/tools/autonomy/cache/governance-facts.json',
    )

    result = module.resolve_activation_payload_for_scope_result(
        tmp_path,
        paths=['packages/demo.py'],
        env={control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: governance_manifest_rel},
    )

    assert result.unwrap() == (activation_payload, 'governance_facts_manifest')


def test_resolve_activation_payload_for_scope_result_emits_core_hook_event(
    tmp_path: Path,
    write_skill: object,
    write_policy: object,
    skill_activation_event_recorder: object,
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    write_policy(tmp_path)

    result = module.resolve_activation_payload_for_scope_result(
        tmp_path,
        paths=['packages/demo.py'],
    )

    assert result.unwrap()[1] == 'resolved_paths'
    assert len(skill_activation_event_recorder.events) == 1
    event = skill_activation_event_recorder.events[0]
    assert event.name == 'tooling.skill_activation.authority.evaluated'
    assert event.severity == 'info'
    assert event.payload['outcome'] == 'success'
    assert event.payload['activation_source'] == 'resolved_paths'
    assert event.payload['active_skill_names'] == ['di-effect-code-change-implementation']
    assert event.payload['activation_skill_count'] == 1
    assert event.payload['paths'] == ['packages/demo.py']
    assert event.context['lane'] == 'repo.runtime.skill_activation'
    assert event.context['owner'] == 'authority'
    assert event.context['correlation_id'] == 'skill_activation.authority:packages/demo.py'
    assert str(event.context['scope_id']).strip()


def test_resolve_activation_payload_for_scope_result_fails_for_invalid_governance_activation_payload(
    tmp_path: Path,
    write_skill: object,
    write_policy: object,
    skill_activation_event_recorder: object,
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    write_policy(tmp_path)
    activation_payload = payload_module.resolve_activation_payload(
        tmp_path,
        paths=['packages/demo.py'],
    )
    _, governance_manifest_rel = governance_facts_manifest.materialize_governance_facts_manifest(
        tmp_path,
        paths=['packages/demo.py'],
        activation_payload=activation_payload,
        output_path='var/tools/autonomy/cache/governance-facts.json',
    )
    manifest_path = tmp_path / governance_manifest_rel
    written = load_json_mapping_file(manifest_path)
    assert written is not None
    activation = written.get('activation')
    assert isinstance(activation, dict)
    activation['schema_version'] = 999
    write_json_mapping_file(manifest_path, written)

    result = module.resolve_activation_payload_for_scope_result(
        tmp_path,
        paths=['packages/demo.py'],
        env={control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: governance_manifest_rel},
    )

    assert isinstance(result, Failure)
    assert str(result.error).startswith('governance-facts activation payload is invalid:')
    assert len(skill_activation_event_recorder.events) == 1
    event = skill_activation_event_recorder.events[0]
    assert event.name == 'tooling.skill_activation.authority.evaluated'
    assert event.severity == 'error'
    assert event.payload['outcome'] == 'failure'
    assert event.payload['error_type'] == 'RuntimeError'
    assert 'governance-facts activation payload is invalid:' in event.payload['error']


def test_load_activation_payload_normalizes_governance_manifest_projection(
    tmp_path: Path,
    write_skill: object,
    write_policy: object,
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    write_policy(tmp_path)
    activation_payload = payload_module.resolve_activation_payload(
        tmp_path,
        paths=['packages/demo.py'],
    )
    _, governance_manifest_rel = governance_facts_manifest.materialize_governance_facts_manifest(
        tmp_path,
        paths=['packages/demo.py'],
        activation_payload=activation_payload,
        output_path='var/tools/autonomy/cache/governance-facts.json',
    )

    facts = module.load_activation_control_plane_facts(
        tmp_path,
        env={control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: governance_manifest_rel},
    )

    assert facts['active_skill_names'] == ['di-effect-code-change-implementation']
    assert facts['activation_source'] == 'governance_facts_manifest'
    written = load_json_mapping_file(tmp_path / governance_manifest_rel)
    assert written['activation']['paths'] == ['packages/demo.py']
