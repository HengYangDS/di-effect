"""Tests for work tracking policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.work_tracking_policy as work_tracking_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert work_tracking_policy.WORK_TRACKING_DEFAULT_PROVIDER == 'control_plane'
    assert 'control_plane' in work_tracking_policy.WORK_TRACKING_ALLOWED_PROVIDERS
    assert 'gitlab' in work_tracking_policy.WORK_TRACKING_ALLOWED_PROVIDERS
    assert 'youtrack' in work_tracking_policy.WORK_TRACKING_ALLOWED_PROVIDERS
    assert work_tracking_policy.WORK_TRACKING_SINGLE_MASTER_PROVIDER == 'control_plane'
    assert 'gitlab' in work_tracking_policy.WORK_TRACKING_ADAPTER_ONLY_PROVIDERS
    assert 'youtrack' in work_tracking_policy.WORK_TRACKING_ADAPTER_ONLY_PROVIDERS
    assert 'control_plane' not in work_tracking_policy.WORK_TRACKING_ADAPTER_ONLY_PROVIDERS
    assert 'DI_EFFECT_GITLAB_PROJECT_ID' in work_tracking_policy.required_env_for_provider('gitlab')
    assert work_tracking_policy.mcp_profile_for_provider('control_plane') == 'agentic-memory'
    assert work_tracking_policy.mcp_profile_for_provider('youtrack') == 'agentic-team'
    assert work_tracking_policy.mcp_profile_for_provider('gitlab') == 'agentic-team-gitlab'
    assert work_tracking_policy.mcp_profile_for_provider('unknown-provider') == 'agentic-memory'


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'work_tracking.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[defaults]',
                'provider = "control_plane"',
                '',
                '[providers]',
                'allowed = ["control_plane", "gitlab"]',
                '',
                '[providers.required_env]',
                'control_plane = []',
                'gitlab = ["DI_EFFECT_GITLAB_URL"]',
                '',
                '[control_plane]',
                'single_master = "control_plane"',
                'adapter_only = []',
            ]
        )
        + '\n',
    )

    monkeypatch.setenv('DI_EFFECT_WORK_TRACKING_POLICY_PATH', str(policy_path))
    module = importlib.reload(work_tracking_policy)
    try:
        assert module.WORK_TRACKING_DEFAULT_PROVIDER == 'control_plane'
        assert module.WORK_TRACKING_ALLOWED_PROVIDERS == ('control_plane', 'gitlab')
        assert module.WORK_TRACKING_SINGLE_MASTER_PROVIDER == 'control_plane'
        assert module.WORK_TRACKING_ADAPTER_ONLY_PROVIDERS == ()
        assert module.required_env_for_provider('gitlab') == ('DI_EFFECT_GITLAB_URL',)
    finally:
        monkeypatch.delenv('DI_EFFECT_WORK_TRACKING_POLICY_PATH', raising=False)
        importlib.reload(module)
