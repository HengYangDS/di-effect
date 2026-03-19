"""Tests for di_effect_tooling.workflow.runtime_provider."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.workflow.runtime_provider import resolve_runtime_provider
from di_effect_tooling.workflow.runtime_provider import runtime_provider_capabilities

# ============================================================================
# Tests
# ============================================================================


def test_resolve_runtime_provider_native_when_work_provider_matches():
    payload = resolve_runtime_provider('control_plane')
    assert payload['runtime_provider'] == 'control_plane'
    assert payload['native'] is True
    assert payload['strategy'] == 'provider-native'
    assert payload['forced_override'] is False


def test_resolve_runtime_provider_native_for_gitlab_provider():
    payload = resolve_runtime_provider('gitlab')
    assert payload['runtime_provider'] == 'gitlab'
    assert payload['native'] is True
    assert payload['strategy'] == 'provider-native'
    assert payload['forced_override'] is False


def test_resolve_runtime_provider_native_for_youtrack_provider():
    payload = resolve_runtime_provider('youtrack')
    assert payload['runtime_provider'] == 'youtrack'
    assert payload['native'] is True
    assert payload['strategy'] == 'provider-native'
    assert payload['forced_override'] is False


def test_resolve_runtime_provider_accepts_explicit_override():
    payload = resolve_runtime_provider('gitlab', runtime_provider='control_plane')
    assert payload['runtime_provider'] == 'control_plane'
    assert payload['native'] is False
    assert payload['strategy'] == 'runtime-override'
    assert payload['forced_override'] is True


def test_resolve_runtime_provider_accepts_noop_override():
    payload = resolve_runtime_provider('gitlab', runtime_provider='noop')
    assert payload['runtime_provider'] == 'noop'
    assert payload['native'] is False
    assert payload['strategy'] == 'runtime-override'
    assert payload['forced_override'] is True


def test_resolve_runtime_provider_rejects_unknown_override():
    with pytest.raises(ConfigError, match='Unsupported runtime provider'):
        resolve_runtime_provider('gitlab', runtime_provider='unsupported-provider')


def test_runtime_provider_capabilities_for_control_plane():
    payload = runtime_provider_capabilities('control_plane')
    assert payload['runtime_provider'] == 'control_plane'
    assert payload['init_supported'] is True
    assert payload['execution_supported'] is True
    assert payload['commit_supported'] is True
    assert payload['task_bootstrap_supported'] is True
    assert payload['events_supported'] is True


def test_runtime_provider_capabilities_for_gitlab():
    payload = runtime_provider_capabilities('gitlab')
    assert payload['runtime_provider'] == 'gitlab'
    assert payload['init_supported'] is True
    assert payload['execution_supported'] is True
    assert payload['commit_supported'] is True
    assert payload['task_bootstrap_supported'] is False
    assert payload['events_supported'] is False


def test_runtime_provider_capabilities_for_youtrack():
    payload = runtime_provider_capabilities('youtrack')
    assert payload['runtime_provider'] == 'youtrack'
    assert payload['init_supported'] is True
    assert payload['execution_supported'] is True
    assert payload['commit_supported'] is True
    assert payload['task_bootstrap_supported'] is False
    assert payload['events_supported'] is False


def test_runtime_provider_capabilities_for_noop_prototype():
    payload = runtime_provider_capabilities('noop')
    assert payload['runtime_provider'] == 'noop'
    assert payload['init_supported'] is True
    assert payload['execution_supported'] is True
    assert payload['commit_supported'] is True
    assert payload['task_bootstrap_supported'] is False
    assert payload['events_supported'] is False
