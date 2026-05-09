"""Tests for changed-scope env-binding helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.process.control_plane_env as control_plane_env
from di_effect_tooling.repo.runtime.changed_scope.binding.control import bind_active_skill_names_env
from di_effect_tooling.repo.runtime.changed_scope.binding.control import (
    bind_active_skill_obligations_env,
)
from di_effect_tooling.repo.runtime.changed_scope.binding.control import (
    bind_changed_scope_authority_env,
)
from di_effect_tooling.repo.runtime.changed_scope.binding.control import (
    clear_active_skill_names_env,
)
from di_effect_tooling.repo.runtime.changed_scope.binding.control import (
    clear_active_skill_obligations_env,
)
from di_effect_tooling.repo.runtime.changed_scope.binding.control import (
    clear_changed_scope_authority_env,
)
from di_effect_tooling.repo.runtime.changed_scope.binding.manifests import (
    bind_active_skill_manifest_env,
)
from di_effect_tooling.repo.runtime.changed_scope.binding.manifests import (
    bind_governance_facts_manifest_env,
)
from di_effect_tooling.repo.runtime.changed_scope.binding.manifests import (
    clear_active_skill_manifest_env,
)
from di_effect_tooling.repo.runtime.changed_scope.binding.manifests import (
    clear_governance_facts_manifest_env,
)

# ============================================================================
# Tests
# ============================================================================


def test_bind_and_clear_canonical_changed_scope_manifest_env_round_trip() -> None:
    env = {}

    bind_governance_facts_manifest_env(env, 'var/tmp/governance.json')
    bind_active_skill_manifest_env(env, 'var/tmp/skills.json')
    bind_active_skill_names_env(env, ('di-effect-docs', 'di-effect-tests'))
    bind_active_skill_obligations_env(
        env,
        {
            'pre_reads': ['rules/agents/agents.md'],
            'post_checks': ['pytest'],
        },
    )
    bind_changed_scope_authority_env(env, 'governance_facts')

    assert env == {
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: 'var/tmp/governance.json',
        control_plane_env.ACTIVE_SKILL_MANIFEST_ENV: 'var/tmp/skills.json',
        control_plane_env.ACTIVE_SKILL_NAMES_ENV: 'di-effect-docs,di-effect-tests',
        control_plane_env.ACTIVE_SKILL_OBLIGATIONS_ENV: (
            '{"pre_reads":["rules/agents/agents.md"],"post_checks":["pytest"]}'
        ),
        control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: 'governance_facts',
    }
    assert clear_governance_facts_manifest_env(env) == 'var/tmp/governance.json'
    assert clear_active_skill_manifest_env(env) == 'var/tmp/skills.json'
    assert clear_active_skill_names_env(env) == 'di-effect-docs,di-effect-tests'
    assert (
        clear_active_skill_obligations_env(env)
        == '{"pre_reads":["rules/agents/agents.md"],"post_checks":["pytest"]}'
    )
    assert clear_changed_scope_authority_env(env) == 'governance_facts'
    assert env == {}
