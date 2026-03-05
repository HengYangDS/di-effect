"""Tests for shared policy loader helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo import policy_loader

# ============================================================================
# Tests
# ============================================================================


def test_normalize_rel_path():
    assert (
        policy_loader.normalize_rel_path(r'.\config\repo\policy.toml') == 'config/repo/policy.toml'
    )


def test_load_toml_policy_with_env_override(monkeypatch, tmp_path):
    policy_path = tmp_path / 'policy.toml'
    policy_path.write_text('[meta]\nversion = 1\n', encoding='utf-8')
    monkeypatch.setenv('TEST_POLICY_PATH', str(policy_path))
    payload = policy_loader.load_toml_policy(
        env_key='TEST_POLICY_PATH',
        default_rel=Path('.config/tooling/repo/missing.toml'),
    )
    assert payload == {'meta': {'version': 1}}
