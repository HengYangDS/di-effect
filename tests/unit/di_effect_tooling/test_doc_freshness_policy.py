"""Tests for doc freshness policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.docs.quality.freshness as doc_freshness_policy
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert doc_freshness_policy.DOC_FRESHNESS_DEFAULT_GOVERNANCE_CONFIG.startswith('.config/')
    assert doc_freshness_policy.DOC_FRESHNESS_DEFAULT_CHANGED_ONLY is True
    assert doc_freshness_policy.DOC_FRESHNESS_DATE_PREFIX_LEN == 10


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'doc_freshness.toml'
    write_toml_mapping(
        policy_path,
        {
            'defaults': {
                'governance_config': './docs/policy.toml',
                'changed_only': False,
                'date_prefix_len': 12,
            }
        },
    )
    monkeypatch.setenv('DI_EFFECT_DOC_FRESHNESS_POLICY_PATH', str(policy_path))
    module = importlib.reload(doc_freshness_policy)
    try:
        assert module.DOC_FRESHNESS_DEFAULT_GOVERNANCE_CONFIG == 'docs/policy.toml'
        assert module.DOC_FRESHNESS_DEFAULT_CHANGED_ONLY is False
        assert module.DOC_FRESHNESS_DATE_PREFIX_LEN == 12
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_FRESHNESS_POLICY_PATH', raising=False)
        importlib.reload(module)
