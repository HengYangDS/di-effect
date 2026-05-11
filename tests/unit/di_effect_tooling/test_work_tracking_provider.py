"""Tests for work-tracking provider resolution helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional

import pytest

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_ADAPTER_ONLY_PROVIDERS
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_ALLOWED_PROVIDERS
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_DEFAULT_PROVIDER
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_SINGLE_MASTER_PROVIDER
from di_effect_tooling.work_tracking.runtime.provider import resolve_control_plane_lock_status
from di_effect_tooling.work_tracking.runtime.provider import resolve_work_provider_name
from di_effect_tooling.work_tracking.runtime.provider import resolve_work_provider_status
from di_effect_tooling.work_tracking.runtime.provider import resolve_work_provider_summary

# ============================================================================
# Private Helpers
# ============================================================================


def _provider_env(provider: str) -> Dict[str, str]:
    """Return minimal ready env for one provider."""
    if provider == 'gitlab':
        return {
            'DI_EFFECT_GITLAB_URL': 'https://gitlab.example.com',
            'DI_EFFECT_GITLAB_TOKEN': 'token',
            'DI_EFFECT_GITLAB_PROJECT_ID': '123',
        }
    return {}


def _first_non_master_provider() -> Optional[str]:
    """Return first provider not equal to the configured single master."""
    for provider in WORK_TRACKING_ALLOWED_PROVIDERS:
        if provider != WORK_TRACKING_SINGLE_MASTER_PROVIDER:
            return provider
    return None


# ============================================================================
# Tests
# ============================================================================


def test_resolve_work_provider_name_defaults_to_policy_default() -> None:
    assert resolve_work_provider_name() == WORK_TRACKING_DEFAULT_PROVIDER


def test_resolve_work_provider_name_rejects_unknown() -> None:
    with pytest.raises(ConfigError, match='Unsupported work provider'):
        resolve_work_provider_name('unknown-provider')


def test_resolve_work_provider_status_reports_missing_env() -> None:
    status = resolve_work_provider_status(
        'gitlab',
        environ={
            'DI_EFFECT_GITLAB_URL': 'https://gitlab.example.com',
        },
    )
    assert status['provider'] == 'gitlab'
    assert status['ready'] is False
    assert status['missing_env'] == [
        'DI_EFFECT_GITLAB_TOKEN',
        'DI_EFFECT_GITLAB_PROJECT_ID',
    ]


def test_resolve_work_provider_status_treats_placeholder_values_as_missing() -> None:
    status = resolve_work_provider_status(
        'gitlab',
        environ={
            'DI_EFFECT_GITLAB_URL': 'https://gitlab.example.com',
            'DI_EFFECT_GITLAB_TOKEN': '__SET_ME__',
            'DI_EFFECT_GITLAB_PROJECT_ID': 'change_me',
        },
    )
    assert status['ready'] is False
    assert status['missing_env'] == [
        'DI_EFFECT_GITLAB_TOKEN',
        'DI_EFFECT_GITLAB_PROJECT_ID',
    ]


def test_resolve_work_provider_summary_ready() -> None:
    summary = resolve_work_provider_summary(
        'control_plane',
        environ={},
    )
    assert summary == 'provider=control_plane ready=yes'


def test_resolve_control_plane_lock_status_blocks_non_master_by_default() -> None:
    provider = _first_non_master_provider()
    if provider is None:
        pytest.skip('No non-master provider configured.')
    status = resolve_control_plane_lock_status(provider, environ=_provider_env(provider))
    assert status['provider'] == provider
    assert status['allowed_in_current_mode'] is False
    assert status['control_plane_locked'] is False
    assert status['violations']


def test_resolve_control_plane_lock_status_allows_adapter_mode_when_enabled() -> None:
    if not WORK_TRACKING_ADAPTER_ONLY_PROVIDERS:
        pytest.skip('No adapter-only providers configured.')
    provider = WORK_TRACKING_ADAPTER_ONLY_PROVIDERS[0]
    status = resolve_control_plane_lock_status(
        provider,
        allow_adapter_mode=True,
        environ=_provider_env(provider),
    )
    assert status['provider'] == provider
    assert status['allowed_in_current_mode'] is True
    assert status['control_plane_locked'] is False
    assert status['violations'] == []
