"""Tests for data API contract helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.artifacts.data_api_contract import build_data_api_contract
from di_effect_data.artifacts.data_api_contract import data_api_contract_from_spec
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step

# ============================================================================
# Private Helpers
# ============================================================================


def _base_metadata() -> object:
    """Return base metadata."""
    return {
        'catalog.name': 'a_share_factor_mart',
        'schema.name': 'a_share_factor_mart',
        'governance.classification': 'internal',
        'ownership.team': 'data-platform',
        'ownership.contact': '#oncall-data',
        'sla.max_duration_s': 2,
        'obs.freshness_sla_s': 300,
    }


# ============================================================================
# Tests
# ============================================================================


def test_build_data_api_contract_extracts_metadata() -> None:
    contract = build_data_api_contract(_base_metadata())
    assert contract.name == 'a_share_factor_mart'
    assert contract.schema_name == 'a_share_factor_mart'
    assert contract.classification == 'internal'
    assert contract.ownership_team == 'data-platform'
    assert contract.ownership_contact == '#oncall-data'
    assert contract.sla_max_duration_s == 2
    assert contract.freshness_sla_s == 300
    payload = contract.to_dict()
    assert payload['name'] == 'a_share_factor_mart'
    assert payload['schema_name'] == 'a_share_factor_mart'
    assert payload['freshness_sla_s'] == 300


def test_build_data_api_contract_requires_name() -> None:
    metadata = dict(_base_metadata())
    metadata.pop('catalog.name')
    with pytest.raises(ValueError):
        build_data_api_contract(metadata)


def test_build_data_api_contract_requires_schema() -> None:
    metadata = dict(_base_metadata())
    metadata.pop('schema.name')
    with pytest.raises(ValueError):
        build_data_api_contract(metadata)


def test_build_data_api_contract_rejects_invalid_sla_types() -> None:
    metadata = dict(_base_metadata())
    metadata['sla.max_duration_s'] = '2'
    with pytest.raises(TypeError):
        build_data_api_contract(metadata)

    metadata = dict(_base_metadata())
    metadata['obs.freshness_sla_s'] = 3.5
    with pytest.raises(TypeError):
        build_data_api_contract(metadata)


def test_data_api_contract_from_spec_uses_pipeline_metadata() -> None:
    spec = pipeline('data_api_spec', metadata=_base_metadata()).build()
    contract = data_api_contract_from_spec(spec)
    assert contract.name == 'a_share_factor_mart'


def test_data_api_contract_from_spec_uses_step_schema_metadata() -> None:
    @step(
        name='publish_api',
        outputs=('ds://serving/orders_api',),
        metadata={'schema.name': 'orders_api_v1'},
    )
    def publish_api() -> None:
        return None

    spec = (
        pipeline(
            'data_api_step_schema',
            metadata={
                'catalog.name': 'orders_api',
                'dataset.id': 'ds://serving/orders_api',
            },
        )
        .steps(publish_api)
        .build()
    )
    contract = data_api_contract_from_spec(spec)
    assert contract.schema_name == 'orders_api_v1'
