"""Tests for resource governance helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.resource.governance as resource_governance
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert '.sql' in resource_governance.RESOURCE_LOCATION_SUFFIXES
    assert Path('resources/packs') == resource_governance.RESOURCE_LOCATION_PACKS_ROOT
    assert '.py' in resource_governance.RESOURCE_URI_SCAN_SUFFIXES


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'resource_rules.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[locations]',
                'suffixes = [".psql"]',
                'packs_root = "./assets/packs"',
                'registry_path = "./assets/registry.json"',
                'allowed_non_pack_prefixes = ["tools/sql/"]',
                'min_pack_parts = 3',
                '',
                '[uris]',
                'scan_suffixes = [".cfg", ".ini"]',
                'allowed_test_orgs = ["sandbox"]',
                'registry_path = "./assets/registry-uris.json"',
            ]
        )
        + '\n',
    )

    monkeypatch.setenv('DI_EFFECT_RESOURCE_RULES_POLICY_PATH', str(policy_path))
    module = importlib.reload(resource_governance)
    try:
        assert module.RESOURCE_LOCATION_SUFFIXES == ('.psql',)
        assert Path('assets/packs') == module.RESOURCE_LOCATION_PACKS_ROOT
        assert Path('assets/registry.json') == module.RESOURCE_LOCATION_REGISTRY_PATH
        assert module.RESOURCE_LOCATION_ALLOWED_NON_PACK_PREFIXES == ('tools/sql/',)
        assert module.RESOURCE_LOCATION_MIN_PACK_PARTS == 3
        assert module.RESOURCE_URI_SCAN_SUFFIXES == ('.cfg', '.ini')
        assert module.RESOURCE_URI_ALLOWED_TEST_ORGS == ('sandbox',)
        assert Path('assets/registry-uris.json') == module.RESOURCE_URI_REGISTRY_PATH
    finally:
        monkeypatch.delenv('DI_EFFECT_RESOURCE_RULES_POLICY_PATH', raising=False)
        importlib.reload(module)
