"""Tests for changed-scope env-projection helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.process.control_plane_env as control_plane_env
import di_effect_tooling.repo.runtime.changed_scope.projection as module

# ============================================================================
# Tests
# ============================================================================


def test_append_governance_facts_env_args_projects_canonical_authority() -> None:
    env_args = []

    module.append_governance_facts_env_args(
        env_args,
        governance_facts_manifest='var/tmp/governance.json',
    )

    assert env_args == [
        '-e',
        'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST=var/tmp/governance.json',
        '-e',
        'DI_EFFECT_CHANGED_SCOPE_AUTHORITY=governance_facts',
    ]


def test_append_governance_facts_env_args_skips_blank_manifest() -> None:
    env_args = []

    module.append_governance_facts_env_args(
        env_args,
        governance_facts_manifest='',
    )

    assert env_args == []


def test_without_governance_facts_control_plane_env_restores_previous_values() -> None:
    env = {
        'DI_EFFECT_CHANGED_SCOPE_INPUT_MANIFEST': 'var/tmp/changed.txt',
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: 'var/tmp/governance.json',
        control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: 'governance_facts',
        control_plane_env.ACTIVE_SKILL_MANIFEST_ENV: 'var/tmp/skills.json',
    }

    with module.without_governance_facts_control_plane_env(env):
        assert 'DI_EFFECT_CHANGED_SCOPE_INPUT_MANIFEST' not in env
        assert control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV not in env
        assert control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV not in env
        assert env[control_plane_env.ACTIVE_SKILL_MANIFEST_ENV] == 'var/tmp/skills.json'

    assert env == {
        'DI_EFFECT_CHANGED_SCOPE_INPUT_MANIFEST': 'var/tmp/changed.txt',
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: 'var/tmp/governance.json',
        control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: 'governance_facts',
        control_plane_env.ACTIVE_SKILL_MANIFEST_ENV: 'var/tmp/skills.json',
    }
