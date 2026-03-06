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


def test_load_toml_policy_default_walks_from_cwd(monkeypatch, tmp_path):
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling'
    nested.mkdir(parents=True)
    policy_path = repo / '.config' / 'tooling' / 'repo' / 'sample.toml'
    policy_path.parent.mkdir(parents=True)
    policy_path.write_text('[meta]\nversion = 2\n', encoding='utf-8')
    monkeypatch.chdir(nested)
    payload = policy_loader.load_toml_policy_default(
        default_rel=Path('.config/tooling/repo/sample.toml')
    )
    assert payload == {'meta': {'version': 2}}


def test_load_toml_policy_override_requires_env(monkeypatch):
    monkeypatch.delenv('TEST_POLICY_PATH', raising=False)
    payload = policy_loader.load_toml_policy_override(env_key='TEST_POLICY_PATH')
    assert payload is None


def test_load_toml_policy_override_supports_relative_path(monkeypatch, tmp_path):
    repo = tmp_path / 'repo'
    repo.mkdir()
    policy_path = repo / 'override.toml'
    policy_path.write_text('[meta]\nversion = 3\n', encoding='utf-8')
    monkeypatch.chdir(repo)
    monkeypatch.setenv('TEST_POLICY_PATH', 'override.toml')
    payload = policy_loader.load_toml_policy_override(env_key='TEST_POLICY_PATH')
    assert payload == {'meta': {'version': 3}}
