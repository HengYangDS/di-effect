"""Tests for doc registry policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.docs.governance.policy as doc_registry_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert doc_registry_policy.DOC_REGISTRY_DEFAULT_ROOT == 'docs'
    assert 'Active' in doc_registry_policy.DOC_REGISTRY_ALLOWED_STATUS
    assert doc_registry_policy.DOC_REGISTRY_DEFAULT_DOMAIN_MAP


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'doc_registry.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[defaults]',
                'root = "docs/custom"',
                'registry = "docs/custom/REGISTRY.md"',
                '',
                '[validation]',
                'doc_id_pattern = "^DOC-[A-Z]+-\\\\d{2}$"',
                'allowed_statuses = ["Active", "Draft"]',
                'domain_map_cols = 4',
                'registry_cols = 6',
                'coverage_exclude_dirs = ["archive", "retired"]',
                '',
                '[[domain_map.fallback]]',
                'prefix = "custom/"',
                'code = "CUS"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_DOC_REGISTRY_POLICY_PATH', str(policy_path))
    module = importlib.reload(doc_registry_policy)
    try:
        assert module.DOC_REGISTRY_DEFAULT_ROOT == 'docs/custom'
        assert module.DOC_REGISTRY_DEFAULT_REGISTRY == 'docs/custom/REGISTRY.md'
        assert module.DOC_REGISTRY_ALLOWED_STATUS == ('Active', 'Draft')
        assert module.DOC_REGISTRY_DOMAIN_MAP_COLS == 4
        assert module.DOC_REGISTRY_REGISTRY_COLS == 6
        assert module.DOC_REGISTRY_COVERAGE_EXCLUDE_DIRS == ('archive', 'retired')
        assert module.DOC_REGISTRY_DEFAULT_DOMAIN_MAP == (('custom/', 'CUS'),)
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_REGISTRY_POLICY_PATH', raising=False)
        importlib.reload(module)
