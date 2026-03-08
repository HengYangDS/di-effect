"""Tests for work tracking policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from di_effect_tooling.repo import work_tracking_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert work_tracking_policy.WORK_TRACKING_DEFAULT_PROVIDER == 'gitlab'
    assert 'gitlab' in work_tracking_policy.WORK_TRACKING_ALLOWED_PROVIDERS
    assert 'youtrack' in work_tracking_policy.WORK_TRACKING_ALLOWED_PROVIDERS
    assert work_tracking_policy.WORK_TRACKING_SINGLE_MASTER_PROVIDER == 'gitlab'
    assert 'youtrack' in work_tracking_policy.WORK_TRACKING_ADAPTER_ONLY_PROVIDERS
    assert (
        'DI_EFFECT_GITLAB_PROJECT_ID'
        in work_tracking_policy.required_env_for_provider('gitlab')
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'work_tracking.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[defaults]',
                'provider = "decp2"',
                '',
                '[providers]',
                'allowed = ["decp2", "gitlab"]',
                '',
                '[providers.required_env]',
                'decp2 = []',
                'gitlab = ["DI_EFFECT_GITLAB_URL"]',
                '',
                '[control_plane]',
                'single_master = "decp2"',
                'adapter_only = []',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    monkeypatch.setenv('DI_EFFECT_WORK_TRACKING_POLICY_PATH', str(policy_path))
    module = importlib.reload(work_tracking_policy)
    try:
        assert module.WORK_TRACKING_DEFAULT_PROVIDER == 'decp2'
        assert module.WORK_TRACKING_ALLOWED_PROVIDERS == ('decp2', 'gitlab')
        assert module.WORK_TRACKING_SINGLE_MASTER_PROVIDER == 'decp2'
        assert module.WORK_TRACKING_ADAPTER_ONLY_PROVIDERS == ()
        assert module.required_env_for_provider('gitlab') == ('DI_EFFECT_GITLAB_URL',)
    finally:
        monkeypatch.delenv('DI_EFFECT_WORK_TRACKING_POLICY_PATH', raising=False)
        importlib.reload(module)
