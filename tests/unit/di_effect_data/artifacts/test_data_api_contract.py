"""Tests for data API contract helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import cast

import pytest

from di_effect_data.artifacts.data_api_contract import build_data_api_contract
from di_effect_data.artifacts.data_api_contract import data_api_contract_from_spec
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from collections.abc import Mapping

    from di_effect_data.pipeline.spec.normalization import StepLike

# ============================================================================
# Private Helpers
# ============================================================================


def _base_metadata() -> dict[str, object]:
    """Return base metadata."""
    return {
        "catalog.name": "a_share_factor_mart",
        "schema.name": "a_share_factor_mart",
        "governance.classification": "internal",
        "ownership.team": "data-platform",
        "ownership.contact": "#oncall-data",
        "sla.max_duration_s": 2,
        "obs.freshness_sla_s": 300,
    }


# ============================================================================
# Tests
# ============================================================================


def test_build_data_api_contract_extracts_metadata() -> None:
    contract = build_data_api_contract(_base_metadata())
    assert contract.name == "a_share_factor_mart"
    assert contract.schema_name == "a_share_factor_mart"
    assert contract.classification == "internal"
    assert contract.ownership_team == "data-platform"
    assert contract.ownership_contact == "#oncall-data"
    assert contract.sla_max_duration_s == 2
    assert contract.freshness_sla_s == 300
    payload = contract.to_dict()
    assert payload["name"] == "a_share_factor_mart"
    assert payload["schema_name"] == "a_share_factor_mart"
    assert payload["freshness_sla_s"] == 300


def test_build_data_api_contract_requires_name() -> None:
    metadata = dict(_base_metadata())
    metadata.pop("catalog.name")
    with pytest.raises(ValueError):
        build_data_api_contract(metadata)


def test_build_data_api_contract_requires_schema() -> None:
    metadata = dict(_base_metadata())
    metadata.pop("schema.name")
    with pytest.raises(ValueError):
        build_data_api_contract(metadata)


def test_build_data_api_contract_rejects_invalid_sla_types() -> None:
    metadata = dict(_base_metadata())
    metadata["sla.max_duration_s"] = "2"
    with pytest.raises(TypeError):
        build_data_api_contract(metadata)

    metadata = dict(_base_metadata())
    metadata["obs.freshness_sla_s"] = 3.5
    with pytest.raises(TypeError):
        build_data_api_contract(metadata)


def test_data_api_contract_from_spec_uses_pipeline_metadata() -> None:
    spec = PipelineSpec(
        name="data_api_spec",
        metadata=_base_metadata(),
        steps=(
            StepSpec(
                name="publish",
                fn=lambda: None,
                metadata={"schema.name": "unrelated_schema"},
            ),
        ),
    )
    contract = data_api_contract_from_spec(spec)
    assert contract == build_data_api_contract(_base_metadata())


def test_data_api_contract_from_spec_uses_step_schema_metadata() -> None:
    @step(
        name="publish_api",
        outputs=("ds://serving/orders_api",),
        metadata={"schema.name": "orders_api_v1"},
    )
    def publish_api() -> None:
        return None

    spec = (
        pipeline(
            "data_api_step_schema",
            metadata={
                "catalog.name": "orders_api",
                "dataset.id": "ds://serving/orders_api",
            },
        )
        .steps(cast("StepLike", publish_api))
        .build()
    )
    contract = data_api_contract_from_spec(spec)
    assert contract.schema_name == "orders_api_v1"


@pytest.mark.parametrize(
    ("dataset_id", "schemas", "expected"),
    [
        (None, ("orders", "orders"), "orders"),
        (None, ("orders", "returns"), None),
        (None, (None, None), None),
        ("ds://selected", ("orders", "returns"), "orders"),
        ("ds://unknown", ("orders", "orders"), None),
        ("ds://unknown", ("orders", "returns"), None),
    ],
)
def test_data_api_schema_resolution_requires_one_selected_schema(
    dataset_id: str | None, schemas: tuple[str | None, str | None], expected: str | None
) -> None:
    metadata = {"catalog.name": "orders"}
    if dataset_id is not None:
        metadata["dataset.id"] = dataset_id
    definitions = [
        ("unrelated", ("ds://unrelated",), {}),
        ("empty", ("ds://selected",), {}),
        ("unspecified", ("ds://selected",), {"schema.name": None}),
        ("publish", ("ds://selected",), {"schema.name": schemas[0]}),
        ("other", ("ds://other",), {"schema.name": schemas[1]}),
    ]
    spec = PipelineSpec(
        name="schema_resolution",
        metadata=metadata,
        steps=tuple(
            StepSpec(name=name, fn=lambda: None, outputs=outputs, metadata=step_metadata)
            for name, outputs, step_metadata in definitions
        ),
    )
    if expected is None:
        with pytest.raises(ValueError, match=r"schema.name is required"):
            data_api_contract_from_spec(spec)
    else:
        contract = data_api_contract_from_spec(spec)
        assert contract.to_dict() == {"name": "orders", "schema_name": expected}


def test_data_api_contract_omits_absent_optional_metadata() -> None:
    metadata = {"catalog.name": "orders", "schema.name": "orders_v1"}
    spec = PipelineSpec(name="orders", steps=(), metadata=metadata)
    assert build_data_api_contract(metadata).to_dict() == {
        "name": "orders",
        "schema_name": "orders_v1",
    }
    assert data_api_contract_from_spec(spec) == build_data_api_contract(metadata)


@pytest.mark.parametrize("schemas", [("orders", "orders"), ("orders", "returns")])
@pytest.mark.parametrize("reverse", [False, True])
def test_data_api_selected_output_requires_an_order_independent_unique_schema(
    schemas: tuple[str, str], *, reverse: bool
) -> None:
    steps = tuple(
        StepSpec(
            name=f"publish_{index}",
            fn=lambda: None,
            outputs=("ds://selected",),
            metadata={"schema.name": schema},
        )
        for index, schema in enumerate(schemas)
    )
    spec = PipelineSpec(
        name="selected_schema",
        metadata={"catalog.name": "orders", "dataset.id": "ds://selected"},
        steps=tuple(reversed(steps)) if reverse else steps,
    )
    if schemas[0] == schemas[1]:
        assert data_api_contract_from_spec(spec).schema_name == "orders"
    else:
        with pytest.raises(ValueError, match=r"schema.name"):
            data_api_contract_from_spec(spec)


def test_data_api_selected_output_does_not_borrow_an_unrelated_schema() -> None:
    spec = PipelineSpec(
        name="selected_schema",
        metadata={"catalog.name": "orders", "dataset.id": "ds://selected"},
        steps=(
            StepSpec(name="selected", fn=lambda: None, outputs=("ds://selected",)),
            StepSpec(
                name="unrelated",
                fn=lambda: None,
                outputs=("ds://other",),
                metadata={"schema.name": "other_schema"},
            ),
        ),
    )
    with pytest.raises(ValueError, match=r"schema.name"):
        data_api_contract_from_spec(spec)


def test_data_api_contract_refuses_wrong_public_input_types() -> None:
    with pytest.raises(TypeError, match="metadata must be a mapping"):
        build_data_api_contract(cast("Mapping[str, object]", None))
    with pytest.raises(TypeError, match="spec must be a PipelineSpec"):
        data_api_contract_from_spec(cast("PipelineSpec", None))
