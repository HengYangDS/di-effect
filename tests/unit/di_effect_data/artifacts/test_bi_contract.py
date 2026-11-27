"""Tests for BI metadata helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.artifacts.bi_contract import bi_contract_from_spec
from di_effect_data.artifacts.bi_contract import build_bi_contract
from di_effect_data.pipeline.dsl.steps import pipeline

# ============================================================================
# Private Helpers
# ============================================================================


def _base_metadata() -> object:
    """Return base metadata."""
    return {
        "bi.model": "a_share_factor_mart",
        "bi.metrics": ["ret", "zscore"],
        "bi.workspace": "quant-research",
        "catalog.name": "a_share_factor_mart",
        "catalog.owner": "data-platform",
        "catalog.tier": "gold",
        "schema.name": "a_share_factor_mart",
        "schema.version": "1",
        "governance.classification": "internal",
        "governance.redact_keys": ["email"],
        "ownership.team": "data-platform",
        "ownership.contact": "#oncall-data",
        "quality.profile": "bi",
        "lineage.emit": True,
    }


# ============================================================================
# Tests
# ============================================================================


def test_build_bi_contract_extracts_metadata() -> None:
    contract = build_bi_contract(_base_metadata())
    assert contract.model == "a_share_factor_mart"
    assert contract.metrics == ("ret", "zscore")
    assert contract.workspace == "quant-research"
    assert contract.catalog_name == "a_share_factor_mart"
    assert contract.catalog_owner == "data-platform"
    assert contract.catalog_tier == "gold"
    assert contract.schema_name == "a_share_factor_mart"
    assert contract.schema_version == "1"
    assert contract.governance_classification == "internal"
    assert contract.governance_redact_keys == ("email",)
    assert contract.ownership_team == "data-platform"
    assert contract.ownership_contact == "#oncall-data"
    assert contract.quality_profile == "bi"
    assert contract.lineage_emit is True
    payload = contract.to_dict()
    assert payload["model"] == "a_share_factor_mart"
    assert payload["metrics"] == ["ret", "zscore"]
    assert payload["catalog_name"] == "a_share_factor_mart"


def test_build_bi_contract_requires_model() -> None:
    metadata = dict(_base_metadata())
    metadata.pop("bi.model")
    with pytest.raises(ValueError):
        build_bi_contract(metadata)


def test_build_bi_contract_rejects_invalid_metrics_type() -> None:
    metadata = dict(_base_metadata())
    metadata["bi.metrics"] = "ret"
    with pytest.raises(TypeError):
        build_bi_contract(metadata)


def test_build_bi_contract_rejects_invalid_redact_keys_type() -> None:
    metadata = dict(_base_metadata())
    metadata["governance.redact_keys"] = "email"
    with pytest.raises(TypeError):
        build_bi_contract(metadata)


def test_bi_contract_from_spec_uses_pipeline_metadata() -> None:
    spec = pipeline("bi_contract_spec", metadata=_base_metadata()).build()
    contract = bi_contract_from_spec(spec)
    assert contract.model == "a_share_factor_mart"
    assert contract.metrics == ("ret", "zscore")
