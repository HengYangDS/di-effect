"""Tests for work-tracking provider resolution helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.work_tracking.provider import resolve_control_plane_lock_status
from di_effect_tooling.work_tracking.provider import resolve_work_provider_name
from di_effect_tooling.work_tracking.provider import resolve_work_provider_status
from di_effect_tooling.work_tracking.provider import resolve_work_provider_summary

# ============================================================================
# Tests
# ============================================================================


def test_resolve_work_provider_name_defaults_to_gitlab():
    assert resolve_work_provider_name() == 'gitlab'


def test_resolve_work_provider_name_rejects_unknown():
    with pytest.raises(ConfigError, match='Unsupported work provider'):
        resolve_work_provider_name('unknown-provider')


def test_resolve_work_provider_status_reports_missing_env():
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


def test_resolve_work_provider_status_treats_placeholder_values_as_missing():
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


def test_resolve_work_provider_summary_ready():
    summary = resolve_work_provider_summary(
        'decp2',
        environ={},
    )
    assert summary == 'provider=decp2 ready=yes'


def test_resolve_control_plane_lock_status_blocks_non_master_by_default():
    status = resolve_control_plane_lock_status(
        'youtrack',
        environ={
            'DI_EFFECT_YOUTRACK_URL': 'https://yt.example.com',
            'DI_EFFECT_YOUTRACK_TOKEN': 'token',
            'DI_EFFECT_YOUTRACK_PROJECT': 'PROJ',
        },
    )
    assert status['provider'] == 'youtrack'
    assert status['allowed_in_current_mode'] is False
    assert status['control_plane_locked'] is False
    assert status['violations']


def test_resolve_control_plane_lock_status_allows_adapter_mode_when_enabled():
    status = resolve_control_plane_lock_status(
        'youtrack',
        allow_adapter_mode=True,
        environ={
            'DI_EFFECT_YOUTRACK_URL': 'https://yt.example.com',
            'DI_EFFECT_YOUTRACK_TOKEN': 'token',
            'DI_EFFECT_YOUTRACK_PROJECT': 'PROJ',
        },
    )
    assert status['provider'] == 'youtrack'
    assert status['allowed_in_current_mode'] is True
    assert status['control_plane_locked'] is False
    assert status['violations'] == []
