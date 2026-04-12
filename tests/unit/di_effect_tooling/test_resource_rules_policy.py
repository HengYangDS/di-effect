"""Tests for resource rules policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import di_effect_tooling.repo.resource_rules_policy as resource_rules_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert '.sql' in resource_rules_policy.RESOURCE_SCRIPT_SUFFIXES
    assert Path('resources/packs') == resource_rules_policy.RESOURCE_SCRIPT_PACKS_ROOT
    assert '.py' in resource_rules_policy.RESOURCE_URI_SCAN_SUFFIXES


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'resource_rules.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[script_locations]',
                'script_suffixes = [".psql"]',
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
    module = importlib.reload(resource_rules_policy)
    try:
        assert module.RESOURCE_SCRIPT_SUFFIXES == ('.psql',)
        assert Path('assets/packs') == module.RESOURCE_SCRIPT_PACKS_ROOT
        assert Path('assets/registry.json') == module.RESOURCE_SCRIPT_REGISTRY_PATH
        assert module.RESOURCE_SCRIPT_ALLOWED_NON_PACK_PREFIXES == ('tools/sql/',)
        assert module.RESOURCE_SCRIPT_MIN_PACK_PARTS == 3
        assert module.RESOURCE_URI_SCAN_SUFFIXES == ('.cfg', '.ini')
        assert module.RESOURCE_URI_ALLOWED_TEST_ORGS == ('sandbox',)
        assert Path('assets/registry-uris.json') == module.RESOURCE_URI_REGISTRY_PATH
    finally:
        monkeypatch.delenv('DI_EFFECT_RESOURCE_RULES_POLICY_PATH', raising=False)
        importlib.reload(module)
