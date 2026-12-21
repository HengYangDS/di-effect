"""Tests for quant data-platform target architecture contracts."""

import pytest

from di_effect_data.platform.target_architecture import CDC_INGRESS
from di_effect_data.platform.target_architecture import DOLPHINDB_EXECUTION_ARTIFACT
from di_effect_data.platform.target_architecture import EXECUTION_ARTIFACTS
from di_effect_data.platform.target_architecture import LAKE_EXCHANGE
from di_effect_data.platform.target_architecture import LOGICAL_QUERY_ARTIFACT
from di_effect_data.platform.target_architecture import STREAM_INGRESS
from di_effect_data.platform.target_architecture import WAREHOUSE_ENGINES
from di_effect_data.platform.target_architecture import PlatformRoleMembrane
from di_effect_data.platform.target_architecture import QuantPlatformTargetArchitecture
from di_effect_data.platform.target_architecture import quant_platform_target_architecture
from di_effect_data.platform.target_architecture import validate_quant_platform_target_architecture


def test_quant_platform_target_selects_primary_planes() -> None:
    target = quant_platform_target_architecture()

    assert validate_quant_platform_target_architecture(target) == ()
    payload = target.to_dict()
    assert payload["schema_version"] == "di-effect.quant-target-architecture.v2"
    assert payload["python_floor"] == ">=3.14"
    assert payload["primary_warehouse"] == "dolphindb"
    assert payload["primary_system_of_record"] == "dolphindb"
    assert payload["open_lakehouse"] == "ducklake"
    assert payload["lakehouse_fallback"] == "iceberg-v2"
    assert payload["compute_roles"] == {
        "arrow": "interchange-abi",
        "polars": "local-external-compute",
        "ray": "optional-distributed-python-compute",
        "dask": "compatibility-only",
    }
    membranes = {row["framework"]: row for row in payload["role_membranes"]}
    assert membranes["dolphindb"]["fallback_path"] == (
        "hot path reads the open lakehouse directly when DolphinDB falls short"
    )
    assert membranes["dolphindb"]["warm_alternate"] == "ducklake-warm-back"
    assert payload["query_boundary"]["logical_artifact"] == LOGICAL_QUERY_ARTIFACT
    assert payload["query_boundary"]["warehouse_execution_artifact"] == DOLPHINDB_EXECUTION_ARTIFACT


def test_the_target_declares_the_dolphindb_engine_roles_and_tiered_storage() -> None:
    payload = quant_platform_target_architecture().to_dict()

    assert payload["warehouse_engines"] == {
        "tsdb": "ticks-snapshots-bars-and-narrow-factors",
        "pkey": "reference-data-entity-mapping-and-cdc-mirrors",
        "iot": "latest-values-and-state",
        "olap": "long-period-aggregates-wide-daily-and-financial",
        "imoltp": "optional-simulated-trading",
        "vectordb": "vector-retrieval",
        "textdb": "text-retrieval",
    }
    assert payload["tiered_storage_options"] == ["hoursToColdVolume", "retentionHours"]


def test_a_changed_engine_role_map_is_reported() -> None:
    changed_engine = QuantPlatformTargetArchitecture(
        warehouse_engines={**WAREHOUSE_ENGINES, "olap": "ticks"}
    )
    changed_tiers = QuantPlatformTargetArchitecture(tiered_storage_options=("retentionHours",))

    assert validate_quant_platform_target_architecture(changed_engine) == (
        "DolphinDB must declare the target engine roles",
    )
    assert validate_quant_platform_target_architecture(changed_tiers) == (
        "tiered storage must use hoursToColdVolume and retentionHours",
    )


def test_the_lake_exchange_is_one_way_with_on_demand_warm_back() -> None:
    payload = quant_platform_target_architecture().to_dict()

    assert payload["lake_exchange"] == {
        "export_direction": "dolphindb-to-lake",
        "export_cut": "closed-trading-day",
        "export_transport": "arrow-python-api-pull",
        "export_cursor": "high-water-mark-and-fingerprint",
        "retention": "delete-past-window-after-export-reconciliation",
        "warm_back": "on-demand-never-dual-write",
    }


def test_a_lake_exchange_with_a_second_writer_is_reported() -> None:
    dual_write = QuantPlatformTargetArchitecture(
        lake_exchange={**LAKE_EXCHANGE, "warm_back": "dual-write"}
    )
    reversed_export = QuantPlatformTargetArchitecture(
        lake_exchange={**LAKE_EXCHANGE, "export_direction": "lake-to-dolphindb"}
    )

    assert validate_quant_platform_target_architecture(dual_write) == (
        "warm-back must load on demand and never dual write",
    )
    assert validate_quant_platform_target_architecture(reversed_export) == (
        "lake export must flow from DolphinDB to the lake",
    )


def test_the_stream_ingress_names_ha_stream_tables_and_orca() -> None:
    payload = quant_platform_target_architecture().to_dict()

    assert payload["stream_ingress"] == {
        "entry": "ha-stream-table",
        "runtime": "orca",
        "exactly_once": "keyed-public-stream-tables",
        "ha_write": "at-least-once-key-deduplicated",
    }
    batch_entry = QuantPlatformTargetArchitecture(
        stream_ingress={**STREAM_INGRESS, "entry": "batch-import"}
    )
    assert validate_quant_platform_target_architecture(batch_entry) == (
        "high-frequency data must enter through HA stream tables",
    )


def test_a_non_orca_stream_runtime_is_reported() -> None:
    target = QuantPlatformTargetArchitecture(stream_ingress={**STREAM_INGRESS, "runtime": "flink"})

    assert validate_quant_platform_target_architecture(target) == (
        "Orca must be the stream runtime",
    )


def test_orca_exactly_once_requires_keyed_public_stream_tables() -> None:
    target = QuantPlatformTargetArchitecture(
        stream_ingress={**STREAM_INGRESS, "exactly_once": "any-public-stream-table"}
    )

    assert validate_quant_platform_target_architecture(target) == (
        "Orca exactly-once requires keyed public stream tables",
    )


def test_ha_stream_table_writes_rely_on_key_deduplication() -> None:
    target = QuantPlatformTargetArchitecture(
        stream_ingress={**STREAM_INGRESS, "ha_write": "transactional"}
    )

    assert validate_quant_platform_target_architecture(target) == (
        "HA stream table writes must be at-least-once and deduplicated by key",
    )


def test_the_cdc_ingress_names_the_mechanism_for_each_source() -> None:
    payload = quant_platform_target_architecture().to_dict()

    assert payload["cdc_ingress"] == {
        "mysql": "subscribeBinlog-pkey-and-append-only-change-table",
        "postgresql": "debezium-kafka-pkey",
        "oracle": "debezium-kafka-pkey",
        "lake-tables": "table_changes-with-persistent-cursor",
        "files-object-storage-apis": "duckle-at-least-once",
    }


@pytest.mark.parametrize("source", sorted(CDC_INGRESS))
def test_a_cdc_source_with_another_mechanism_is_reported(source: str) -> None:
    target = QuantPlatformTargetArchitecture(
        cdc_ingress={**CDC_INGRESS, source: "another-mechanism"}
    )

    assert validate_quant_platform_target_architecture(target) == (
        "CDC ingress must name the declared mechanism for each source",
    )


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        (
            QuantPlatformTargetArchitecture(open_lakehouse="iceberg-v2"),
            ("DuckLake must be the open lakehouse",),
        ),
        (
            QuantPlatformTargetArchitecture(lakehouse_fallback="delta"),
            ("Iceberg v2 must remain the lakehouse fallback",),
        ),
        (
            QuantPlatformTargetArchitecture(
                lake_exchange={**LAKE_EXCHANGE, "export_cut": "intraday"}
            ),
            ("lake export must cut at a closed trading day",),
        ),
        (
            QuantPlatformTargetArchitecture(
                lake_exchange={**LAKE_EXCHANGE, "export_transport": "jdbc"}
            ),
            ("lake export must pull the partition by Arrow through the Python API",),
        ),
        (
            QuantPlatformTargetArchitecture(
                lake_exchange={**LAKE_EXCHANGE, "export_cursor": "statement-offset"}
            ),
            ("lake export must track a high-water mark and fingerprint",),
        ),
        (
            QuantPlatformTargetArchitecture(
                lake_exchange={**LAKE_EXCHANGE, "retention": "keep-all"}
            ),
            ("warehouse partitions past the window are deleted after export and reconciliation",),
        ),
        (
            QuantPlatformTargetArchitecture(stream_ingress={**STREAM_INGRESS, "sink": "kafka"}),
            ("stream ingress must name only the declared keys",),
        ),
        (
            QuantPlatformTargetArchitecture(
                lake_exchange={**LAKE_EXCHANGE, "export_mode": "continuous"}
            ),
            ("lake exchange must name only the declared keys",),
        ),
    ],
    ids=[
        "open-lakehouse",
        "lakehouse-fallback",
        "export-cut",
        "export-transport",
        "export-cursor",
        "retention",
        "stream-ingress-extra-key",
        "lake-exchange-extra-key",
    ],
)
def test_each_changed_target_declaration_is_reported(
    target: QuantPlatformTargetArchitecture, expected: tuple[str, ...]
) -> None:
    assert validate_quant_platform_target_architecture(target) == expected


def test_tiered_storage_options_may_be_listed_in_either_order() -> None:
    target = QuantPlatformTargetArchitecture(
        tiered_storage_options=("retentionHours", "hoursToColdVolume")
    )

    assert validate_quant_platform_target_architecture(target) == ()


def test_quant_platform_target_requires_role_membrane_deletion_tests() -> None:
    payload = quant_platform_target_architecture().to_dict()

    membranes = payload["role_membranes"]
    assert {row["framework"] for row in membranes} >= {
        "orca",
        "dolphindb",
        "ducklake",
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
                framework="orca",
                role="intraday-stream-runtime",
                deletion_test="Stream graphs can be disabled from repo-owned artifacts.",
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
        "orca",
        "dolphindb",
        "ducklake",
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
