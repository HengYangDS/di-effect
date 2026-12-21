"""Quant data-platform target architecture contract.

Responsibility: expose the selected Python 3.14+ quant platform target as structured data.
Usage: import from planning, proof, and capability-pack tests that need target-plane evidence.
Boundary: target contract only; no backend execution, network IO, or provider mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from attrs import field
from attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

QUANT_TARGET_ARCHITECTURE_SCHEMA_VERSION = "di-effect.quant-target-architecture.v2"
PYTHON_TARGET_FLOOR = ">=3.14"
PRIMARY_WAREHOUSE = "dolphindb"
OPEN_LAKEHOUSE = "ducklake"
LAKEHOUSE_FALLBACK = "iceberg-v2"
WAREHOUSE_ENGINES = {
    "tsdb": "ticks-snapshots-bars-and-narrow-factors",
    "pkey": "reference-data-entity-mapping-and-cdc-mirrors",
    "iot": "latest-values-and-state",
    "olap": "long-period-aggregates-wide-daily-and-financial",
    "imoltp": "optional-simulated-trading",
    "vectordb": "vector-retrieval",
    "textdb": "text-retrieval",
}
TIERED_STORAGE_OPTIONS = ("hoursToColdVolume", "retentionHours")
STREAM_INGRESS = {
    "entry": "ha-stream-table",
    "runtime": "orca",
    "exactly_once": "keyed-public-stream-tables",
    "ha_write": "at-least-once-key-deduplicated",
}
CDC_INGRESS = {
    "mysql": "subscribeBinlog-pkey-and-append-only-change-table",
    "postgresql": "debezium-kafka-pkey",
    "oracle": "debezium-kafka-pkey",
    "lake-tables": "table_changes-with-persistent-cursor",
    "files-object-storage-apis": "duckle-at-least-once",
}
LAKE_EXCHANGE = {
    "export_direction": "dolphindb-to-lake",
    "export_cut": "closed-trading-day",
    "export_transport": "arrow-python-api-pull",
    "export_cursor": "high-water-mark-and-fingerprint",
    "retention": "delete-past-window-after-export-reconciliation",
    "warm_back": "on-demand-never-dual-write",
}
LOGICAL_QUERY_ARTIFACT = "substrait.logical"
DOLPHINDB_EXECUTION_ARTIFACT = "dolphindb.execution"
EXECUTION_ARTIFACTS = (
    "transition",
    "ingest",
    "warehouse-execution",
    "python-compute",
    "quality",
    "metadata-emission",
    "service-projection",
)
COMPUTE_ROLES = {
    "arrow": "interchange-abi",
    "polars": "local-external-compute",
    "ray": "optional-distributed-python-compute",
    "dask": "compatibility-only",
}

# ============================================================================
# Public API
# ============================================================================


@frozen
class PlatformRoleMembrane:
    """One selected framework role membrane."""

    membrane_id: str
    framework: str
    role: str
    canonical_inputs: tuple[str, ...] = field(factory=tuple, converter=tuple)
    runtime_outputs: tuple[str, ...] = field(factory=tuple, converter=tuple)
    proof_obligations: tuple[str, ...] = field(factory=tuple, converter=tuple)
    fallback_path: str = ""
    warm_alternate: str = ""
    cold_exit_substrate: str = ""
    forbidden_ownership: tuple[str, ...] = field(factory=tuple, converter=tuple)
    deletion_test: str = ""

    def to_dict(self) -> dict:
        """Return a JSON-friendly membrane projection."""
        return {
            "membrane_id": self.membrane_id,
            "framework": self.framework,
            "role": self.role,
            "canonical_inputs": list(self.canonical_inputs),
            "runtime_outputs": list(self.runtime_outputs),
            "proof_obligations": list(self.proof_obligations),
            "fallback_path": self.fallback_path,
            "warm_alternate": self.warm_alternate,
            "cold_exit_substrate": self.cold_exit_substrate,
            "forbidden_ownership": list(self.forbidden_ownership),
            "deletion_test": self.deletion_test,
        }


def quant_platform_role_membranes() -> tuple[PlatformRoleMembrane, ...]:
    """Return role membranes for selected target frameworks."""
    return (
        PlatformRoleMembrane(
            membrane_id="membrane.stream.orca",
            framework="orca",
            role="intraday-stream-graph-runtime",
            canonical_inputs=("StreamTable", "StreamGraphSpec"),
            runtime_outputs=("orca.stream-graph", "stream.evidence"),
            proof_obligations=("keyed-public-stream-tables", "replay-on-the-same-code-path"),
            fallback_path="DolphinDB stream engines consume the same stream tables directly",
            warm_alternate="dolphindb-native-stream-engine",
            cold_exit_substrate="stream graph spec plus stream table schemas",
            forbidden_ownership=(
                "dataset-semantics",
                "warehouse-table-layout",
                "python-epoch-truth",
            ),
            deletion_test="Orca stream graphs can be disabled without losing warehouse state.",
        ),
        PlatformRoleMembrane(
            membrane_id="membrane.data.warehouse.dolphindb",
            framework=PRIMARY_WAREHOUSE,
            role="primary-warehouse-and-compute-hub",
            canonical_inputs=("WarehouseExecutionArtifact", "DatasetContract"),
            runtime_outputs=("dolphindb.script", "warehouse.evidence"),
            proof_obligations=("native-script-rendered", "schema-contract-validated"),
            fallback_path="hot path reads the open lakehouse directly when DolphinDB falls short",
            warm_alternate="ducklake-warm-back",
            cold_exit_substrate="dataset contracts plus exported table manifests",
            forbidden_ownership=("semantic-ir", "query-logical-artifact", "lineage-truth"),
            deletion_test="DolphinDB scripts are replaceable from execution artifacts.",
        ),
        PlatformRoleMembrane(
            membrane_id="membrane.data.lakehouse.ducklake",
            framework=OPEN_LAKEHOUSE,
            role="open-lakehouse-history",
            canonical_inputs=("ClosedTradingDayPartition", "LakeExportManifest"),
            runtime_outputs=("ducklake.snapshot", "lake.export.evidence"),
            proof_obligations=("one-writer-per-table", "export-reconciled-with-checksum"),
            fallback_path="Iceberg v2 with Lakekeeper as the fallback lake format",
            warm_alternate=LAKEHOUSE_FALLBACK,
            cold_exit_substrate="exported table manifests plus dataset contracts",
            forbidden_ownership=(
                "service-window-state",
                "intraday-stream-state",
                "python-epoch-truth",
            ),
            deletion_test="Exported lake tables are rebuilt from manifests into another reader.",
        ),
        PlatformRoleMembrane(
            membrane_id="membrane.governance.catalog.openmetadata",
            framework="openmetadata",
            role="metadata-governance-plane",
            canonical_inputs=("DatasetContract", "LineageEvent", "QualityEvidence"),
            runtime_outputs=("openmetadata.create-table-request", "metadata.evidence"),
            proof_obligations=("request-matches-server-schema", "table-round-trip-proven"),
            fallback_path="repo-owned metadata payloads remain persisted as evidence",
            warm_alternate="local metadata manifest",
            cold_exit_substrate="metadata payload bundle",
            forbidden_ownership=("dataset-identity", "quality-truth", "execution-ir"),
            deletion_test="OpenMetadata tables replay from repo-owned catalog entries.",
        ),
        PlatformRoleMembrane(
            membrane_id="membrane.compute.local.polars",
            framework="polars",
            role="local-external-python-compute",
            canonical_inputs=("ArrowTable", "PythonComputeArtifact"),
            runtime_outputs=("python-compute.evidence",),
            proof_obligations=("arrow-abi-preserved", "bounded-compute-role"),
            fallback_path="DolphinDB-native or repo-local Python fallback",
            warm_alternate="dolphindb-native-compute",
            cold_exit_substrate="Arrow interchange artifact",
            forbidden_ownership=("warehouse-state", "pipeline-semantics", "scheduler-semantics"),
            deletion_test="Polars compute can be disabled without losing warehouse state.",
        ),
    )


@frozen
class QuantPlatformTargetArchitecture:
    """Selected quant platform target contract."""

    target_id: str = "quant-platform.python312.target"
    python_floor: str = PYTHON_TARGET_FLOOR
    primary_warehouse: str = PRIMARY_WAREHOUSE
    primary_system_of_record: str = PRIMARY_WAREHOUSE
    open_lakehouse: str = OPEN_LAKEHOUSE
    lakehouse_fallback: str = LAKEHOUSE_FALLBACK
    warehouse_engines: Mapping[str, str] = field(factory=lambda: dict(WAREHOUSE_ENGINES))
    tiered_storage_options: tuple[str, ...] = field(
        factory=lambda: TIERED_STORAGE_OPTIONS, converter=tuple
    )
    stream_ingress: Mapping[str, str] = field(factory=lambda: dict(STREAM_INGRESS))
    cdc_ingress: Mapping[str, str] = field(factory=lambda: dict(CDC_INGRESS))
    lake_exchange: Mapping[str, str] = field(factory=lambda: dict(LAKE_EXCHANGE))
    compute_roles: Mapping[str, str] = field(factory=lambda: dict(COMPUTE_ROLES))
    execution_artifacts: tuple[str, ...] = EXECUTION_ARTIFACTS
    logical_query_artifact: str = LOGICAL_QUERY_ARTIFACT
    warehouse_execution_artifact: str = DOLPHINDB_EXECUTION_ARTIFACT
    role_membranes: tuple[PlatformRoleMembrane, ...] = field(factory=tuple, converter=tuple)

    def __attrs_post_init__(self) -> None:
        """Install the default role membranes when omitted."""
        if not self.role_membranes:
            object.__setattr__(self, "role_membranes", quant_platform_role_membranes())

    def to_dict(self) -> dict:
        """Return a JSON-friendly architecture projection."""
        return {
            "schema_version": QUANT_TARGET_ARCHITECTURE_SCHEMA_VERSION,
            "target_id": self.target_id,
            "python_floor": self.python_floor,
            "primary_warehouse": self.primary_warehouse,
            "primary_system_of_record": self.primary_system_of_record,
            "open_lakehouse": self.open_lakehouse,
            "lakehouse_fallback": self.lakehouse_fallback,
            "warehouse_engines": dict(self.warehouse_engines),
            "tiered_storage_options": list(self.tiered_storage_options),
            "stream_ingress": dict(self.stream_ingress),
            "cdc_ingress": dict(self.cdc_ingress),
            "lake_exchange": dict(self.lake_exchange),
            "compute_roles": dict(self.compute_roles),
            "execution_artifacts": list(self.execution_artifacts),
            "query_boundary": {
                "logical_artifact": self.logical_query_artifact,
                "warehouse_execution_artifact": self.warehouse_execution_artifact,
            },
            "role_membranes": [membrane.to_dict() for membrane in self.role_membranes],
            "support_claim": "target-contract-only",
        }


def quant_platform_target_architecture() -> QuantPlatformTargetArchitecture:
    """Return the selected Python 3.14+ quant platform target contract."""
    return QuantPlatformTargetArchitecture()


def validate_quant_platform_target_architecture(
    target: QuantPlatformTargetArchitecture,
) -> tuple[str, ...]:
    """Return validation issues for one target architecture contract."""
    issues = list(_target_plane_issues(target))
    issues.extend(_warehouse_role_issues(target))
    issues.extend(_stream_ingress_issues(target))
    issues.extend(_cdc_ingress_issues(target))
    issues.extend(_lake_exchange_issues(target))
    issues.extend(_compute_role_issues(target))
    issues.extend(_query_boundary_issues(target))
    issues.extend(_execution_artifact_issues(target))
    issues.extend(_role_membrane_issues(target))
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _target_plane_issues(target: QuantPlatformTargetArchitecture) -> tuple[str, ...]:
    issues = []
    if target.python_floor != PYTHON_TARGET_FLOOR:
        issues.append("python floor must be >=3.14")
    if target.primary_warehouse != PRIMARY_WAREHOUSE:
        issues.append("DolphinDB must be the primary warehouse")
    if target.primary_system_of_record != target.primary_warehouse:
        issues.append("primary system of record must match primary warehouse")
    if target.open_lakehouse != OPEN_LAKEHOUSE:
        issues.append("DuckLake must be the open lakehouse")
    if target.lakehouse_fallback != LAKEHOUSE_FALLBACK:
        issues.append("Iceberg v2 must remain the lakehouse fallback")
    return tuple(issues)


def _warehouse_role_issues(target: QuantPlatformTargetArchitecture) -> tuple[str, ...]:
    issues = []
    if dict(target.warehouse_engines) != WAREHOUSE_ENGINES:
        issues.append("DolphinDB must declare the target engine roles")
    if tuple(sorted(target.tiered_storage_options)) != tuple(sorted(TIERED_STORAGE_OPTIONS)):
        issues.append("tiered storage must use hoursToColdVolume and retentionHours")
    return tuple(issues)


def _stream_ingress_issues(target: QuantPlatformTargetArchitecture) -> tuple[str, ...]:
    issues = []
    ingress = target.stream_ingress
    if ingress.get("entry") != STREAM_INGRESS["entry"]:
        issues.append("high-frequency data must enter through HA stream tables")
    if ingress.get("runtime") != STREAM_INGRESS["runtime"]:
        issues.append("Orca must be the stream runtime")
    if ingress.get("exactly_once") != STREAM_INGRESS["exactly_once"]:
        issues.append("Orca exactly-once requires keyed public stream tables")
    if ingress.get("ha_write") != STREAM_INGRESS["ha_write"]:
        issues.append("HA stream table writes must be at-least-once and deduplicated by key")
    if set(ingress) - set(STREAM_INGRESS):
        issues.append("stream ingress must name only the declared keys")
    return tuple(issues)


def _cdc_ingress_issues(target: QuantPlatformTargetArchitecture) -> tuple[str, ...]:
    if dict(target.cdc_ingress) != CDC_INGRESS:
        return ("CDC ingress must name the declared mechanism for each source",)
    return ()


def _lake_exchange_issues(target: QuantPlatformTargetArchitecture) -> tuple[str, ...]:
    issues = []
    exchange = target.lake_exchange
    if exchange.get("export_direction") != LAKE_EXCHANGE["export_direction"]:
        issues.append("lake export must flow from DolphinDB to the lake")
    if exchange.get("export_cut") != LAKE_EXCHANGE["export_cut"]:
        issues.append("lake export must cut at a closed trading day")
    if exchange.get("export_transport") != LAKE_EXCHANGE["export_transport"]:
        issues.append("lake export must pull the partition by Arrow through the Python API")
    if exchange.get("export_cursor") != LAKE_EXCHANGE["export_cursor"]:
        issues.append("lake export must track a high-water mark and fingerprint")
    if exchange.get("retention") != LAKE_EXCHANGE["retention"]:
        issues.append(
            "warehouse partitions past the window are deleted after export and reconciliation"
        )
    if exchange.get("warm_back") != LAKE_EXCHANGE["warm_back"]:
        issues.append("warm-back must load on demand and never dual write")
    if set(exchange) - set(LAKE_EXCHANGE):
        issues.append("lake exchange must name only the declared keys")
    return tuple(issues)


def _compute_role_issues(target: QuantPlatformTargetArchitecture) -> tuple[str, ...]:
    issues = []
    if target.compute_roles.get("arrow") != "interchange-abi":
        issues.append("Arrow must remain the interchange ABI")
    if target.compute_roles.get("dask") != "compatibility-only":
        issues.append("Dask must remain compatibility-only")
    return tuple(issues)


def _query_boundary_issues(target: QuantPlatformTargetArchitecture) -> tuple[str, ...]:
    issues = []
    if target.logical_query_artifact != LOGICAL_QUERY_ARTIFACT:
        issues.append("Substrait must remain a logical query artifact")
    if target.warehouse_execution_artifact != DOLPHINDB_EXECUTION_ARTIFACT:
        issues.append("DolphinDB execution must use DolphinDB-native artifacts")
    return tuple(issues)


def _execution_artifact_issues(target: QuantPlatformTargetArchitecture) -> tuple[str, ...]:
    missing_artifacts = set(EXECUTION_ARTIFACTS) - set(target.execution_artifacts)
    if not missing_artifacts:
        return ()
    return ("missing execution artifacts: {}".format(",".join(sorted(missing_artifacts))),)


def _role_membrane_issues(target: QuantPlatformTargetArchitecture) -> tuple[str, ...]:
    issues = []
    for membrane in target.role_membranes:
        if not membrane.deletion_test:
            issues.append(f"{membrane.membrane_id} missing deletion test")
        if not membrane.forbidden_ownership:
            issues.append(f"{membrane.membrane_id} missing forbidden ownership")
    return tuple(issues)
