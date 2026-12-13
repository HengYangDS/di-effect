"""Tests for quant data-platform target architecture contracts."""

from di_effect_data.platform.target_architecture import DOLPHINDB_EXECUTION_ARTIFACT
from di_effect_data.platform.target_architecture import EXECUTION_ARTIFACTS
from di_effect_data.platform.target_architecture import LOGICAL_QUERY_ARTIFACT
from di_effect_data.platform.target_architecture import PlatformRoleMembrane
from di_effect_data.platform.target_architecture import QuantPlatformTargetArchitecture
from di_effect_data.platform.target_architecture import quant_platform_target_architecture
from di_effect_data.platform.target_architecture import validate_quant_platform_target_architecture


def test_quant_platform_target_selects_primary_planes() -> None:
    target = quant_platform_target_architecture()

    assert validate_quant_platform_target_architecture(target) == ()
    payload = target.to_dict()
    assert payload["python_floor"] == ">=3.14"
    assert payload["primary_warehouse"] == "dolphindb"
    assert payload["primary_system_of_record"] == "dolphindb"
    assert payload["primary_ingest"] == "seatunnel"
    assert payload["ingest_engine_policy"] == {
        "default": "zeta",
        "fallback": "flink",
        "compatibility_ingress": "debezium",
    }
    assert payload["compute_roles"] == {
        "arrow": "interchange-abi",
        "polars": "local-external-compute",
        "ray": "optional-distributed-python-compute",
        "dask": "compatibility-only",
    }
    membranes = {row["framework"]: row for row in payload["role_membranes"]}
    assert membranes["dolphindb"]["fallback_path"] == (
        "archive or replay surfaces remain outside primary SoR"
    )
    assert membranes["dolphindb"]["warm_alternate"] == "file-archive-replay"
    assert payload["query_boundary"]["logical_artifact"] == LOGICAL_QUERY_ARTIFACT
    assert payload["query_boundary"]["warehouse_execution_artifact"] == DOLPHINDB_EXECUTION_ARTIFACT


def test_quant_platform_target_requires_role_membrane_deletion_tests() -> None:
    payload = quant_platform_target_architecture().to_dict()

    membranes = payload["role_membranes"]
    assert {row["framework"] for row in membranes} >= {
        "seatunnel",
        "dolphindb",
        "openmetadata",
        "polars",
    }
    assert all(row["deletion_test"] for row in membranes)
    assert all(row["forbidden_ownership"] for row in membranes)


def test_quant_platform_target_validation_rejects_peer_warehouse() -> None:
    target = QuantPlatformTargetArchitecture(primary_warehouse="duckdb")

    assert validate_quant_platform_target_architecture(target) == (
        "DolphinDB must be the primary warehouse",
        "primary system of record must match primary warehouse",
    )


def test_quant_platform_target_validation_reports_incomplete_role_membranes() -> None:
    target = QuantPlatformTargetArchitecture(
        role_membranes=(
            PlatformRoleMembrane(
                membrane_id="membrane.test.no-deletion-test",
                framework="polars",
                role="local-compute",
                forbidden_ownership=("warehouse-state",),
            ),
            PlatformRoleMembrane(
                membrane_id="membrane.test.no-forbidden-ownership",
                framework="seatunnel",
                role="primary-ingest",
                deletion_test="Plans can be regenerated from repo-owned artifacts.",
            ),
        )
    )

    assert validate_quant_platform_target_architecture(target) == (
        "membrane.test.no-deletion-test missing deletion test",
        "membrane.test.no-forbidden-ownership missing forbidden ownership",
    )


def test_the_target_declares_exactly_the_seven_execution_artifact_kinds() -> None:
    payload = quant_platform_target_architecture().to_dict()

    assert payload["execution_artifacts"] == [
        "transition",
        "ingest",
        "warehouse-execution",
        "python-compute",
        "quality",
        "metadata-emission",
        "service-projection",
    ]
    assert payload["query_boundary"]["logical_artifact"] == LOGICAL_QUERY_ARTIFACT


def test_a_target_missing_an_execution_artifact_is_reported() -> None:
    target = QuantPlatformTargetArchitecture(
        execution_artifacts=tuple(kind for kind in EXECUTION_ARTIFACTS if kind != "quality")
    )

    assert validate_quant_platform_target_architecture(target) == (
        "missing execution artifacts: quality",
    )


def test_a_non_substrait_logical_artifact_is_reported() -> None:
    target = QuantPlatformTargetArchitecture(logical_query_artifact="duckdb.logical")

    assert validate_quant_platform_target_architecture(target) == (
        "Substrait must remain a logical query artifact",
    )


def test_a_non_native_warehouse_execution_artifact_is_reported() -> None:
    target = QuantPlatformTargetArchitecture(warehouse_execution_artifact="substrait.execution")

    assert validate_quant_platform_target_architecture(target) == (
        "DolphinDB execution must use DolphinDB-native artifacts",
    )


def test_every_role_membrane_states_its_full_record() -> None:
    membranes = quant_platform_target_architecture().to_dict()["role_membranes"]

    assert membranes
    assert {row["framework"] for row in membranes} == {
        "seatunnel",
        "dolphindb",
        "openmetadata",
        "polars",
    }
    for membrane in membranes:
        for field_name in (
            "canonical_inputs",
            "runtime_outputs",
            "proof_obligations",
            "fallback_path",
            "warm_alternate",
            "cold_exit_substrate",
            "forbidden_ownership",
            "deletion_test",
        ):
            assert membrane[field_name], (membrane["membrane_id"], field_name)
