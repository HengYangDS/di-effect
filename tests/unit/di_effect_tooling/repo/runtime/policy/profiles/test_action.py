"""Tests for runtime action-profile resolution."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_tooling.repo.runtime.policy.profiles.action import action_profile_defaults
from di_effect_tooling.repo.runtime.policy.profiles.action import action_profile_env_key
from di_effect_tooling.repo.runtime.policy.profiles.action import action_profile_env_key_for_surface
from di_effect_tooling.repo.runtime.policy.profiles.action import action_profile_table

# ============================================================================
# Tests
# ============================================================================


def test_action_profile_env_key_for_surface_resolves_command_surface() -> None:
    assert (
        action_profile_env_key_for_surface('command:policy.run')
        == 'DI_EFFECT_RUN_POLICY_PROFILE_PATH'
    )


def test_action_profile_env_key_for_surface_rejects_unknown_surface() -> None:
    with pytest.raises(ValueError, match='Unknown action profile surface'):
        action_profile_env_key_for_surface('command:missing')


def test_action_profile_env_key_still_resolves_action_id() -> None:
    assert action_profile_env_key('act:run_policy') == 'DI_EFFECT_RUN_POLICY_PROFILE_PATH'


def test_action_profile_defaults_returns_required_string_keyed_table() -> None:
    defaults = action_profile_defaults('act:run_policy')

    assert defaults['policy_mode'] == ''
    assert defaults['list_gates'] is False


def test_action_profile_table_rejects_missing_required_table() -> None:
    with pytest.raises(TypeError, match='must define mapping defaults'):
        action_profile_table({}, 'defaults', action_id='act:demo')
