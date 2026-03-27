"""Tests for shared policy loader helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy_loader as policy_loader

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


def test_load_toml_policy_strict_uses_default_payload(monkeypatch, tmp_path):
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling'
    nested.mkdir(parents=True)
    default_path = repo / '.config' / 'tooling' / 'repo' / 'strict.toml'
    default_path.parent.mkdir(parents=True)
    default_path.write_text('[limits]\nmax = 10\n', encoding='utf-8')
    monkeypatch.chdir(nested)
    monkeypatch.delenv('TEST_POLICY_PATH', raising=False)
    payload = policy_loader.load_toml_policy_strict(
        env_key='TEST_POLICY_PATH',
        default_rel=Path('.config/tooling/repo/strict.toml'),
    )
    assert payload == {'limits': {'max': 10}}


def test_load_toml_policy_strict_merges_partial_override(monkeypatch, tmp_path):
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling'
    nested.mkdir(parents=True)
    default_path = repo / '.config' / 'tooling' / 'repo' / 'strict.toml'
    default_path.parent.mkdir(parents=True)
    default_path.write_text(
        '[limits]\nmax = 10\nmin = 2\n\n[paths]\nout = "var/reports/default.json"\n',
        encoding='utf-8',
    )
    override_path = repo / 'override.toml'
    override_path.write_text('[limits]\nmax = 20\n', encoding='utf-8')
    monkeypatch.chdir(nested)
    monkeypatch.setenv('TEST_POLICY_PATH', str(override_path))
    payload = policy_loader.load_toml_policy_strict(
        env_key='TEST_POLICY_PATH',
        default_rel=Path('.config/tooling/repo/strict.toml'),
    )
    assert payload == {
        'limits': {'max': 20, 'min': 2},
        'paths': {'out': 'var/reports/default.json'},
    }


def test_load_toml_policy_strict_rejects_unknown_key(monkeypatch, tmp_path):
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling'
    nested.mkdir(parents=True)
    default_path = repo / '.config' / 'tooling' / 'repo' / 'strict.toml'
    default_path.parent.mkdir(parents=True)
    default_path.write_text('[limits]\nmax = 10\n', encoding='utf-8')
    override_path = repo / 'override.toml'
    override_path.write_text('[limits]\nmax = 20\nother = 1\n', encoding='utf-8')
    monkeypatch.chdir(nested)
    monkeypatch.setenv('TEST_POLICY_PATH', str(override_path))
    with pytest.raises(ValueError, match='unknown key'):
        policy_loader.load_toml_policy_strict(
            env_key='TEST_POLICY_PATH',
            default_rel=Path('.config/tooling/repo/strict.toml'),
        )


def test_load_toml_policy_strict_rejects_type_mismatch(monkeypatch, tmp_path):
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling'
    nested.mkdir(parents=True)
    default_path = repo / '.config' / 'tooling' / 'repo' / 'strict.toml'
    default_path.parent.mkdir(parents=True)
    default_path.write_text('[limits]\nmax = 10\n', encoding='utf-8')
    override_path = repo / 'override.toml'
    override_path.write_text('[limits]\nmax = "twenty"\n', encoding='utf-8')
    monkeypatch.chdir(nested)
    monkeypatch.setenv('TEST_POLICY_PATH', str(override_path))
    with pytest.raises(ValueError, match='invalid type'):
        policy_loader.load_toml_policy_strict(
            env_key='TEST_POLICY_PATH',
            default_rel=Path('.config/tooling/repo/strict.toml'),
        )


def test_load_toml_policy_strict_accepts_list_item_matching_later_template(
    monkeypatch,
    tmp_path,
):
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling'
    nested.mkdir(parents=True)
    default_path = repo / '.config' / 'tooling' / 'repo' / 'strict.toml'
    default_path.parent.mkdir(parents=True)
    default_path.write_text(
        '\n'.join(
            [
                '[[items]]',
                'kind = "simple"',
                'value = 1',
                '',
                '[[items]]',
                'kind = "profiled"',
                'value = 2',
                'extra = true',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    override_path = repo / 'override.toml'
    override_path.write_text(
        '\n'.join(
            [
                '[[items]]',
                'kind = "override"',
                'value = 3',
                'extra = false',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.chdir(nested)
    monkeypatch.setenv('TEST_POLICY_PATH', str(override_path))
    payload = policy_loader.load_toml_policy_strict(
        env_key='TEST_POLICY_PATH',
        default_rel=Path('.config/tooling/repo/strict.toml'),
    )
    assert payload == {'items': [{'kind': 'override', 'value': 3, 'extra': False}]}


def test_load_toml_policy_strict_requires_default(monkeypatch, tmp_path):
    repo = tmp_path / 'repo'
    repo.mkdir()
    monkeypatch.chdir(repo)
    with pytest.raises(FileNotFoundError, match='default policy'):
        policy_loader.load_toml_policy_strict(
            env_key='TEST_POLICY_PATH',
            default_rel=Path('.config/tooling/repo/missing.toml'),
        )


def test_load_toml_pkgdata_profile_strict_uses_packaged_baseline(monkeypatch, tmp_path):
    repo = tmp_path / 'repo'
    nested = repo / 'scripts'
    nested.mkdir(parents=True)
    monkeypatch.chdir(nested)

    payload = policy_loader.load_toml_pkgdata_profile_strict(
        package='di_effect_tooling',
        pkgdata_rel=('pkgdata', 'profiles', 'automation', 'daily_snapshots.toml'),
        default_rel=Path('.config/tooling/automation/daily_snapshots.toml'),
    )

    assert payload['defaults']['artifacts_dir'] == 'var/artifacts/golden_path'
    assert payload['defaults']['include_examples'] is False


def test_load_toml_pkgdata_profile_strict_merges_repo_override(monkeypatch, tmp_path):
    repo = tmp_path / 'repo'
    nested = repo / 'scripts'
    override_path = repo / '.config' / 'tooling' / 'automation' / 'daily_snapshots.toml'
    nested.mkdir(parents=True)
    override_path.parent.mkdir(parents=True)
    override_path.write_text(
        '[defaults]\ninclude_examples = true\nartifacts_dir = "var/artifacts/custom"\n',
        encoding='utf-8',
    )
    monkeypatch.chdir(nested)

    payload = policy_loader.load_toml_pkgdata_profile_strict(
        package='di_effect_tooling',
        pkgdata_rel=('pkgdata', 'profiles', 'automation', 'daily_snapshots.toml'),
        default_rel=Path('.config/tooling/automation/daily_snapshots.toml'),
    )

    assert payload['defaults']['include_examples'] is True
    assert payload['defaults']['artifacts_dir'] == 'var/artifacts/custom'
    assert payload['defaults']['include_e2e'] is False
