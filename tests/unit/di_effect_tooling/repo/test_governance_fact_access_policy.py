"""Tests for governance-fact access policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.governance.access._facts.policy as policy_module
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    policy = policy_module.load_governance_fact_access_policy()

    assert Path('packages') in policy.scan_roots
    assert Path('.githooks') in policy.scan_roots
    assert '.py' in policy.scan_suffixes
    assert 'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST' in policy.manifest_env_names
    assert 'DI_EFFECT_ACTIVE_SKILL_MANIFEST' in policy.manifest_env_names
    assert 'DI_EFFECT_ACTIVE_SKILL_NAMES' in policy.manifest_env_names
    assert 'DI_EFFECT_ACTIVE_SKILL_OBLIGATIONS' in policy.manifest_env_names
    assert 'DI_EFFECT_CHANGED_SCOPE_AUTHORITY' in policy.manifest_env_names
    assert 'GOVERNANCE_FACTS_MANIFEST_ENV' in policy.manifest_env_identifiers
    assert 'ACTIVE_SKILL_MANIFEST_ENV' in policy.manifest_env_identifiers
    assert 'ACTIVE_SKILL_NAMES_ENV' in policy.manifest_env_identifiers
    assert 'ACTIVE_SKILL_OBLIGATIONS_ENV' in policy.manifest_env_identifiers
    assert 'CHANGED_SCOPE_AUTHORITY_ENV' in policy.manifest_env_identifiers
    assert 'bind_governance_facts_manifest_env' in policy.transport_writer_tokens
    assert 'bind_active_skill_obligations_env' in policy.transport_writer_tokens
    assert 'clear_changed_scope_authority_env' in policy.transport_writer_tokens
    assert 'load_governance_facts_payload' in policy.raw_reader_tokens
    assert 'materialize_resolved_governance_facts_manifest' in policy.raw_materializer_tokens
    assert '--tests-governance-facts-manifest' in policy.retired_alias_tokens
    assert 'tests_governance_facts_manifest' in policy.retired_alias_tokens
    assert 'tests_changed_scope_count' in policy.retired_alias_tokens
    assert 'active_skill_names' in policy.weak_field_tokens
    assert 'activation_obligations' in policy.weak_field_tokens
    assert policy.fail_on_stale_allowlist is True
    assert (
        Path('packages/di-effect-tooling/src/di_effect_tooling/process/control_plane_env.py')
        in policy.allowed_paths
    )
    assert (
        Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/skill_activation/policy/authority.py'
        )
        in policy.reader_allowed_paths
    )
    assert (
        Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/skill_activation/payload.py'
        )
        not in policy.reader_allowed_paths
    )
    assert (
        Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/changed_scope/frontloading.py'
        )
        in policy.writer_allowed_paths
    )
    assert (
        Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/changed_scope/scope_materialization.py'
        )
        in policy.materializer_allowed_paths
    )
    assert (
        Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/skill_activation/policy/obligations.py'
        )
        in policy.weak_field_allowed_paths
    )
    assert (
        Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/skill_activation/views/projection.py'
        )
        in policy.weak_field_allowed_paths
    )
    assert (
        Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/changed_scope/governance_facts/payload.py'
        )
        in policy.weak_field_allowed_paths
    )
    assert (
        Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/changed_scope/control_plane_env.py'
        )
        in policy.allowed_paths
    )
    assert (
        Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/changed_scope/governance_facts/manifest.py'
        )
        in policy.allowed_paths
    )
    assert (
        Path('packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/skill_activation.py')
        not in policy.allowed_paths
    )
    assert (
        Path('packages/di-effect-tooling/src/di_effect_tooling/process/changed_scope.py')
        in policy.allowed_paths
    )


def test_default_allowlisted_paths_exist_in_repo() -> None:
    root = repository_root()
    policy = policy_module.load_governance_fact_access_policy()

    missing = [path.as_posix() for path in policy.allowed_paths if not (root / path).is_file()]
    missing.extend(
        path.as_posix() for path in policy.reader_allowed_paths if not (root / path).is_file()
    )
    missing.extend(
        path.as_posix() for path in policy.writer_allowed_paths if not (root / path).is_file()
    )
    missing.extend(
        path.as_posix() for path in policy.materializer_allowed_paths if not (root / path).is_file()
    )
    missing.extend(
        path.as_posix() for path in policy.weak_field_allowed_paths if not (root / path).is_file()
    )

    assert missing == []


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'governance_fact_access.toml'
    write_toml_mapping(
        policy_path,
        {
            'scan': {
                'roots': ['packages'],
                'suffixes': ['.pyi'],
            },
            'allow': {
                'paths': [
                    './packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'
                ],
                'reader_paths': ['./packages/governance_reader.py'],
                'writer_paths': ['./packages/frontloading.py'],
                'materializer_paths': ['./packages/materialization.py'],
                'weak_field_paths': ['./packages/projection.py'],
            },
            'rules': {
                'manifest_env_names': ['DI_EFFECT_GOVERNANCE_FACTS_MANIFEST'],
                'manifest_env_identifiers': ['GOVERNANCE_FACTS_MANIFEST_ENV'],
                'raw_reader_tokens': ['load_governance_facts_payload'],
                'transport_writer_tokens': ['bind_governance_facts_manifest_env'],
                'raw_materializer_tokens': ['materialize_resolved_governance_facts_manifest'],
                'retired_alias_tokens': ['--tests-governance-facts-manifest'],
                'weak_field_tokens': ['active_skill_names', 'activation_obligations'],
                'fail_on_stale_allowlist': False,
            },
            'guidance': {
                'segments': ['first', 'second'],
            },
        },
    )
    monkeypatch.setenv(policy_module.GOVERNANCE_FACT_ACCESS_POLICY_ENV, str(policy_path))
    policy_module.load_governance_fact_access_policy.cache_clear()
    module = importlib.reload(policy_module)
    try:
        policy = module.load_governance_fact_access_policy()
        assert policy.scan_roots == (Path('packages'),)
        assert policy.scan_suffixes == ('.pyi',)
        assert policy.allowed_paths == (
            Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'),
        )
        assert policy.reader_allowed_paths == (Path('packages/governance_reader.py'),)
        assert policy.writer_allowed_paths == (Path('packages/frontloading.py'),)
        assert policy.materializer_allowed_paths == (Path('packages/materialization.py'),)
        assert policy.weak_field_allowed_paths == (Path('packages/projection.py'),)
        assert policy.manifest_env_names == ('DI_EFFECT_GOVERNANCE_FACTS_MANIFEST',)
        assert policy.manifest_env_identifiers == ('GOVERNANCE_FACTS_MANIFEST_ENV',)
        assert policy.raw_reader_tokens == ('load_governance_facts_payload',)
        assert policy.transport_writer_tokens == ('bind_governance_facts_manifest_env',)
        assert policy.raw_materializer_tokens == ('materialize_resolved_governance_facts_manifest',)
        assert policy.retired_alias_tokens == ('--tests-governance-facts-manifest',)
        assert policy.weak_field_tokens == ('active_skill_names', 'activation_obligations')
        assert policy.fail_on_stale_allowlist is False
        assert policy.guidance_hint == 'first; second'
    finally:
        monkeypatch.delenv(policy_module.GOVERNANCE_FACT_ACCESS_POLICY_ENV, raising=False)
        module.load_governance_fact_access_policy.cache_clear()
        importlib.reload(module)
