"""Tests for quant data-platform target architecture contracts."""

from di_effect_data.platform.target_architecture import DOLPHINDB_EXECUTION_ARTIFACT
from di_effect_data.platform.target_architecture import LOGICAL_QUERY_ARTIFACT
from di_effect_data.platform.target_architecture import PlatformRoleMembrane
from di_effect_data.platform.target_architecture import QuantPlatformTargetArchitecture
from di_effect_data.platform.target_architecture import quant_platform_target_architecture
from di_effect_data.platform.target_architecture import validate_quant_platform_target_architecture


def test_quant_platform_target_selects_primary_planes() -> None:
    target = quant_platform_target_architecture()

    assert validate_quant_platform_target_architecture(target) == ()
    payload = target.to_dict()
    assert payload["python_floor"] == ">=3.12"
    assert payload["primary_warehouse"] == "dolphindb"
    assert payload["primary_system_of_record"] == "dolphindb"
    assert payload["primary_ingest"] == "seatunnel"
    assert payload["ingest_engine_policy"] == {
        "default": "zeta",
        "fallback": "flink",
        "compatibility_ingress": "debezium",
    }
    assert payload["compute_roles"]["arrow"] == "interchange-abi"
    assert payload["compute_roles"]["dask"] == "compatibility-only"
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
