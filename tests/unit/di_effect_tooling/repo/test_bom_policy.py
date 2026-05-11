"""Tests for BOM policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.quality.bom as bom_policy
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert bom_policy.BOM_CACHE_ENABLE_ENV == 'DI_EFFECT_BOM_CACHE'
    assert bom_policy.BOM_CACHE_PATH_ENV == 'DI_EFFECT_BOM_CACHE_PATH'
    assert bom_policy.BOM_DEFAULT_CACHE_PATH == 'var/cache/bom.json'
    assert bom_policy.BOM_CACHE_VERSION == 1


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'bom.toml'
    write_toml_mapping(
        policy_path,
        {
            'cache': {
                'enable_env': 'ENV_A',
                'path_env': 'ENV_B',
                'default_path': './cache/bom_custom.json',
                'version': 3,
            }
        },
    )
    monkeypatch.setenv('DI_EFFECT_BOM_POLICY_PATH', str(policy_path))
    module = importlib.reload(bom_policy)
    try:
        assert module.BOM_CACHE_ENABLE_ENV == 'ENV_A'
        assert module.BOM_CACHE_PATH_ENV == 'ENV_B'
        assert module.BOM_DEFAULT_CACHE_PATH == 'cache/bom_custom.json'
        assert module.BOM_CACHE_VERSION == 3
    finally:
        monkeypatch.delenv('DI_EFFECT_BOM_POLICY_PATH', raising=False)
        importlib.reload(module)
