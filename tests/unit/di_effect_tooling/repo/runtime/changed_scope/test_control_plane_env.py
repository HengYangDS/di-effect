"""Tests for runtime control-plane env groupings."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.process.control_plane_authority as control_plane_authority
import di_effect_tooling.process.control_plane_env as control_plane_env
import di_effect_tooling.repo.runtime.changed_scope.control_plane_env as module

# ============================================================================
# Tests
# ============================================================================


def test_control_plane_transport_groups_are_stable() -> None:
    assert (
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV,
        control_plane_env.ACTIVE_SKILL_MANIFEST_ENV,
    ) == module.CONTROL_PLANE_MANIFEST_ENV_NAMES
    assert (
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV,
        control_plane_env.ACTIVE_SKILL_MANIFEST_ENV,
    ) == module.ALL_CONTROL_PLANE_MANIFEST_ENV_NAMES
    assert (
        control_plane_env.ACTIVE_SKILL_MANIFEST_ENV,
        control_plane_env.ACTIVE_SKILL_NAMES_ENV,
        control_plane_env.ACTIVE_SKILL_OBLIGATIONS_ENV,
    ) == module.SKILL_ACTIVATION_TRANSPORT_ENV_NAMES
    assert (
        control_plane_env.ACTIVE_SKILL_NAMES_ENV,
        control_plane_env.ACTIVE_SKILL_OBLIGATIONS_ENV,
        control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV,
    ) == module.CONTROL_PLANE_VALUE_ENV_NAMES
    assert (
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV,
        control_plane_env.ACTIVE_SKILL_MANIFEST_ENV,
        control_plane_env.ACTIVE_SKILL_NAMES_ENV,
        control_plane_env.ACTIVE_SKILL_OBLIGATIONS_ENV,
        control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV,
    ) == module.CONTROL_PLANE_TRANSPORT_ENV_NAMES
    assert (
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV,
        control_plane_env.ACTIVE_SKILL_MANIFEST_ENV,
        control_plane_env.ACTIVE_SKILL_NAMES_ENV,
        control_plane_env.ACTIVE_SKILL_OBLIGATIONS_ENV,
        control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV,
    ) == module.ALL_CONTROL_PLANE_TRANSPORT_ENV_NAMES
    assert (
        control_plane_env.ACTIVE_SKILL_MANIFEST_ENV,
        control_plane_env.ACTIVE_SKILL_NAMES_ENV,
        control_plane_env.ACTIVE_SKILL_OBLIGATIONS_ENV,
    ) == module.SHADOW_SUPPRESSED_CONTROL_PLANE_ENV_NAMES
    assert (
        control_plane_env.ACTIVE_SKILL_MANIFEST_ENV,
    ) == module.SHADOW_SUPPRESSED_MANIFEST_ENV_NAMES


def test_governance_facts_authoritative_when_manifest_is_bound() -> None:
    assert control_plane_authority.governance_facts_authoritative(
        governance_facts_manifest='var/tmp/governance.json'
    )


def test_canonical_changed_scope_authority_promotes_bound_governance_manifest() -> None:
    assert (
        control_plane_authority.canonical_changed_scope_authority(
            governance_facts_manifest='var/tmp/governance.json'
        )
        == control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY
    )


def test_governance_facts_binding_env_projects_manifest_and_authority() -> None:
    assert control_plane_authority.governance_facts_binding_env('var/tmp/governance.json') == {
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: 'var/tmp/governance.json',
        control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: (
            control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY
        ),
    }


def test_semantic_value_helpers_normalize_env_payloads() -> None:
    env = {
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: ' var/tmp/governance.json ',
        control_plane_env.ACTIVE_SKILL_MANIFEST_ENV: ' var/tmp/skills.json ',
        control_plane_env.ACTIVE_SKILL_NAMES_ENV: 'docs, tests , ,governance',
        control_plane_env.ACTIVE_SKILL_OBLIGATIONS_ENV: (
            ' {"pre_reads":["rules/agents/agents.md"],"post_checks":["pytest"]} '
        ),
        control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: ' governance_facts ',
    }

    assert control_plane_env.governance_facts_manifest_value(env=env) == 'var/tmp/governance.json'
    assert control_plane_env.active_skill_manifest_value(env=env) == 'var/tmp/skills.json'
    assert control_plane_env.active_skill_names(env=env) == ('docs', 'tests', 'governance')
    assert control_plane_env.active_skill_obligations(env=env) == {
        'pre_reads': ('rules/agents/agents.md',),
        'post_checks': ('pytest',),
    }
    assert control_plane_env.changed_scope_authority_value(env=env) == 'governance_facts'
