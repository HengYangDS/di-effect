"""Canonical repository examples catalog.

Responsibility:
    Own example path selection and proof-kind classification.
Usage:
    Import constants from the example document reader and tests.
Boundary:
    No example behavior or proof content.
"""

# ============================================================================
# Imports
# ============================================================================

from dataclasses import dataclass
from typing import Literal

# ============================================================================
# Types and Constants
# ============================================================================

ExampleSubject = Literal["core", "pipeline_dsl", "data_platform"]
ExampleProofKind = Literal["payload", "exit-code", "spec-source"]

# ============================================================================
# Public API
# ============================================================================


@dataclass(frozen=True, slots=True)
class ExampleCatalogEntry:
    """One public example inventory record."""

    path: str
    subject: ExampleSubject
    leaf: str
    proof_kind: ExampleProofKind
    support_boundary: str
    default_sweep: bool = False
    data_platform_workflow: bool = False
    e2e_opt_in: bool = False


@dataclass(frozen=True, slots=True)
class NotebookCatalogEntry:
    """One interactive notebook reference record."""

    path: str
    subject: ExampleSubject
    leaf: str
    reference_example_path: str
    support_boundary: str


# ============================================================================
# Private Helpers
# ============================================================================


def _catalog_paths(
    *,
    subject: ExampleSubject | None = None,
    proof_kind: ExampleProofKind | None = None,
    default_sweep: bool | None = None,
    data_platform_workflow: bool | None = None,
    e2e_opt_in: bool | None = None,
) -> tuple[str, ...]:
    """Return catalog paths matching the requested record attributes."""
    return tuple(
        entry.path
        for entry in EXAMPLE_CATALOG
        if (subject is None or entry.subject == subject)
        and (proof_kind is None or entry.proof_kind == proof_kind)
        and (default_sweep is None or entry.default_sweep == default_sweep)
        and (
            data_platform_workflow is None or entry.data_platform_workflow == data_platform_workflow
        )
        and (e2e_opt_in is None or entry.e2e_opt_in == e2e_opt_in)
    )


def _single_catalog_path(
    *,
    subject: ExampleSubject | None = None,
    proof_kind: ExampleProofKind | None = None,
    default_sweep: bool | None = None,
    data_platform_workflow: bool | None = None,
    e2e_opt_in: bool | None = None,
) -> str:
    """Return exactly one catalog path matching the requested filters."""
    paths = _catalog_paths(
        subject=subject,
        proof_kind=proof_kind,
        default_sweep=default_sweep,
        data_platform_workflow=data_platform_workflow,
        e2e_opt_in=e2e_opt_in,
    )
    if len(paths) != 1:
        filters = {
            "subject": subject,
            "proof_kind": proof_kind,
            "default_sweep": default_sweep,
            "data_platform_workflow": data_platform_workflow,
            "e2e_opt_in": e2e_opt_in,
        }
        msg = f"Expected exactly one example catalog path for {filters!r}; found {len(paths)}."
        raise ValueError(msg)
    return paths[0]


def _notebook_paths(*, subject: ExampleSubject | None = None) -> tuple[str, ...]:
    """Return notebook paths matching the requested record attributes."""
    return tuple(
        entry.path for entry in NOTEBOOK_CATALOG if subject is None or entry.subject == subject
    )


def _notebook_reference_example_paths(*, subject: ExampleSubject | None = None) -> tuple[str, ...]:
    """Return executable reference paths for matching notebook records."""
    return tuple(
        entry.reference_example_path
        for entry in NOTEBOOK_CATALOG
        if subject is None or entry.subject == subject
    )


def _data_platform_payload(path: str, leaf: str, boundary: str) -> ExampleCatalogEntry:
    """Return one data-platform payload catalog entry."""
    return ExampleCatalogEntry(
        path,
        subject="data_platform",
        leaf=leaf,
        proof_kind="payload",
        support_boundary=boundary,
        data_platform_workflow=True,
    )


# ============================================================================
# Module State
# ============================================================================

EXAMPLE_CATALOG = (
    ExampleCatalogEntry(
        "examples/core/dependency_injection/injector_basics.py",
        subject="core",
        leaf="dependency_injection",
        proof_kind="exit-code",
        support_boundary="core dependency registration and resolution",
        default_sweep=True,
    ),
    ExampleCatalogEntry(
        "examples/core/dependency_injection/injector_dependencies.py",
        subject="core",
        leaf="dependency_injection",
        proof_kind="exit-code",
        support_boundary="core dependency graph wiring",
    ),
    ExampleCatalogEntry(
        "examples/core/dependency_injection/injector_providers.py",
        subject="core",
        leaf="dependency_injection",
        proof_kind="exit-code",
        support_boundary="core factory-backed dependency providers",
        default_sweep=True,
    ),
    ExampleCatalogEntry(
        "examples/core/dependency_injection/injector_scopes.py",
        subject="core",
        leaf="dependency_injection",
        proof_kind="exit-code",
        support_boundary="core dependency lifetime scopes",
    ),
    ExampleCatalogEntry(
        "examples/core/dependency_injection/injector_async.py",
        subject="core",
        leaf="dependency_injection",
        proof_kind="exit-code",
        support_boundary="core async dependency resolution",
        default_sweep=True,
    ),
    ExampleCatalogEntry(
        "examples/core/results/result_basics.py",
        subject="core",
        leaf="results",
        proof_kind="exit-code",
        support_boundary="core Result values for expected errors",
    ),
    ExampleCatalogEntry(
        "examples/core/results/result_patterns.py",
        subject="core",
        leaf="results",
        proof_kind="exit-code",
        support_boundary="core Result composition patterns",
    ),
    ExampleCatalogEntry(
        "examples/core/effects/effect_basics.py",
        subject="core",
        leaf="effects",
        proof_kind="exit-code",
        support_boundary="core contextual Effect execution",
    ),
    ExampleCatalogEntry(
        "examples/core/effects/effect_patterns.py",
        subject="core",
        leaf="effects",
        proof_kind="exit-code",
        support_boundary="core Effect composition patterns",
    ),
    ExampleCatalogEntry(
        "examples/core/effects/computation_basics.py",
        subject="core",
        leaf="effects",
        proof_kind="exit-code",
        support_boundary="core computation wrapper behavior",
    ),
    ExampleCatalogEntry(
        "examples/core/advanced/factory.py",
        subject="core",
        leaf="advanced",
        proof_kind="exit-code",
        support_boundary="core service factory contracts",
    ),
    ExampleCatalogEntry(
        "examples/core/advanced/markers.py",
        subject="core",
        leaf="advanced",
        proof_kind="exit-code",
        support_boundary="core injection marker variants",
    ),
    ExampleCatalogEntry(
        "examples/core/advanced/lazy_dependencies.py",
        subject="core",
        leaf="advanced",
        proof_kind="exit-code",
        support_boundary="core lazy dependency references",
    ),
    ExampleCatalogEntry(
        "examples/pipeline_dsl/pipeline_hello_world.py",
        subject="pipeline_dsl",
        leaf="authoring",
        proof_kind="exit-code",
        support_boundary="minimal PipelineSpec authoring",
        default_sweep=True,
    ),
    ExampleCatalogEntry(
        "examples/pipeline_dsl/pipeline.py",
        subject="pipeline_dsl",
        leaf="authoring",
        proof_kind="exit-code",
        support_boundary="pipeline graph export and validation",
    ),
    ExampleCatalogEntry(
        "examples/pipeline_dsl/pipeline_steps.py",
        subject="pipeline_dsl",
        leaf="authoring",
        proof_kind="exit-code",
        support_boundary="pipeline step decorator patterns",
    ),
    ExampleCatalogEntry(
        "examples/pipeline_dsl/spec_plan_runner.py",
        subject="pipeline_dsl",
        leaf="runtime",
        proof_kind="exit-code",
        support_boundary="Spec, Plan, and Runner boundary",
    ),
    _data_platform_payload(
        "examples/data_platform/ingestion/connectors/database.py",
        "ingestion",
        "database connector factory payloads",
    ),
    ExampleCatalogEntry(
        "examples/data_platform/ingestion/connectors/dataframe.py",
        subject="data_platform",
        leaf="ingestion",
        proof_kind="payload",
        support_boundary="DataFrame connector payloads",
        default_sweep=True,
        data_platform_workflow=True,
    ),
    ExampleCatalogEntry(
        "examples/data_platform/ingestion/connectors/rdbms.py",
        subject="data_platform",
        leaf="ingestion",
        proof_kind="payload",
        support_boundary="RDBMS ingestion pipeline payloads",
        default_sweep=True,
        data_platform_workflow=True,
    ),
    _data_platform_payload(
        "examples/data_platform/ingestion/connectors/redis.py",
        "ingestion",
        "Redis snapshot ingestion payloads",
    ),
    _data_platform_payload(
        "examples/data_platform/ingestion/connectors/dolphindb.py",
        "ingestion",
        "DolphinDB time-series ingestion payloads",
    ),
    _data_platform_payload(
        "examples/data_platform/ingestion/storage/hybrid.py",
        "ingestion",
        "hybrid object-store and database storage payloads",
    ),
    _data_platform_payload(
        "examples/data_platform/ingestion/storage/memmap.py",
        "ingestion",
        "memory-map storage payloads",
    ),
    _data_platform_payload(
        "examples/data_platform/ingestion/storage/object_store.py",
        "ingestion",
        "object-store ingestion payloads",
    ),
    _data_platform_payload(
        "examples/data_platform/cdc_pit/cdc_to_pit.py",
        "cdc_pit",
        "CDC event handling and point-in-time state payloads",
    ),
    _data_platform_payload(
        "examples/data_platform/cdc_pit/binlog_realtime.py", "cdc_pit", "binlog-style CDC payloads"
    ),
    _data_platform_payload(
        "examples/data_platform/fusion/multi_source_fusion.py",
        "fusion",
        "multi-source fusion payloads",
    ),
    _data_platform_payload(
        "examples/data_platform/fusion/multi_source_pit.py",
        "fusion",
        "multi-source PIT alignment payloads",
    ),
    _data_platform_payload(
        "examples/data_platform/fusion/multi_sink.py", "fusion", "multi-sink fanout payloads"
    ),
    _data_platform_payload(
        "examples/data_platform/quant/fundamental_pit.py",
        "quant",
        "fundamental PIT and factor payloads",
    ),
    _data_platform_payload(
        "examples/data_platform/quant/minute_bars.py", "quant", "minute-bar feature payloads"
    ),
    _data_platform_payload(
        "examples/data_platform/quant/tick_snapshot.py", "quant", "tick snapshot feature payloads"
    ),
    _data_platform_payload(
        "examples/data_platform/quant/daily_two_source.py",
        "quant",
        "daily two-source compare, correction and gate payloads",
    ),
    _data_platform_payload(
        "examples/data_platform/governance/quality_lineage.py",
        "governance",
        "quality and lineage payloads",
    ),
    _data_platform_payload(
        "examples/data_platform/governance/catalog_governance.py",
        "governance",
        "catalog governance payloads",
    ),
    _data_platform_payload(
        "examples/data_platform/governance/compliance.py",
        "governance",
        "compliance guardrail payloads",
    ),
    _data_platform_payload(
        "examples/data_platform/observability/pipeline_monitoring.py",
        "observability",
        "pipeline monitoring payloads",
    ),
    _data_platform_payload(
        "examples/data_platform/observability/hot_path_health.py",
        "observability",
        "hot-path health payloads",
    ),
    _data_platform_payload(
        "examples/data_platform/streaming/micro_batch.py",
        "streaming",
        "micro-batch streaming payloads",
    ),
    _data_platform_payload(
        "examples/data_platform/feature_store/reference_pipeline.py",
        "feature_store",
        "feature-store reference payloads",
    ),
    ExampleCatalogEntry(
        "examples/data_platform/orchestration/factor_scheduler.py",
        subject="data_platform",
        leaf="orchestration",
        proof_kind="exit-code",
        support_boundary="local orchestration smoke run without scheduler support claim",
        data_platform_workflow=True,
    ),
    ExampleCatalogEntry(
        "examples/data_platform/orchestration/web_flask.py",
        subject="data_platform",
        leaf="orchestration",
        proof_kind="exit-code",
        support_boundary="local WSGI smoke run without service-platform support claim",
        default_sweep=True,
        data_platform_workflow=True,
    ),
    ExampleCatalogEntry(
        "examples/data_platform/hot_path/pipeline.py",
        subject="data_platform",
        leaf="hot_path",
        proof_kind="spec-source",
        support_boundary="hot-path spec source before provider projection",
    ),
    ExampleCatalogEntry(
        "examples/data_platform/archive/pipeline.py",
        subject="data_platform",
        leaf="archive",
        proof_kind="spec-source",
        support_boundary="archive reconcile spec before Dagster projection",
    ),
    ExampleCatalogEntry(
        "examples/data_platform/lakehouse/pipeline.py",
        subject="data_platform",
        leaf="lakehouse",
        proof_kind="spec-source",
        support_boundary="lakehouse curated export spec before Dagster projection",
    ),
    ExampleCatalogEntry(
        "examples/data_platform/research/pipeline.py",
        subject="data_platform",
        leaf="research",
        proof_kind="spec-source",
        support_boundary="research bar factors spec before Dagster projection",
    ),
    ExampleCatalogEntry(
        "examples/data_platform/compare/pipeline.py",
        subject="data_platform",
        leaf="compare",
        proof_kind="spec-source",
        support_boundary="daily two-source compare spec before Dagster projection",
    ),
    ExampleCatalogEntry(
        "examples/data_platform/quant/daily_factor_pipeline.py",
        subject="data_platform",
        leaf="quant",
        proof_kind="payload",
        support_boundary="opt-in e2e quant workflow requiring integration dependencies",
        e2e_opt_in=True,
    ),
)

NOTEBOOK_CATALOG = (
    NotebookCatalogEntry(
        "examples/core/notebooks/quickstart/hello-di.ipynb",
        subject="core",
        leaf="dependency_injection",
        reference_example_path="examples/core/dependency_injection/injector_basics.py",
        support_boundary="interactive dependency injection reference without workflow proof status",
    ),
    NotebookCatalogEntry(
        "examples/core/notebooks/quickstart/result-patterns.ipynb",
        subject="core",
        leaf="results",
        reference_example_path="examples/core/results/result_patterns.py",
        support_boundary="interactive Result reference without workflow proof status",
    ),
    NotebookCatalogEntry(
        "examples/pipeline_dsl/notebooks/quickstart/first-pipeline.ipynb",
        subject="pipeline_dsl",
        leaf="authoring",
        reference_example_path="examples/pipeline_dsl/pipeline_hello_world.py",
        support_boundary=(
            "interactive PipelineSpec authoring reference without workflow proof status"
        ),
    ),
    NotebookCatalogEntry(
        "examples/pipeline_dsl/notebooks/quickstart/runtime-patterns.ipynb",
        subject="pipeline_dsl",
        leaf="runtime",
        reference_example_path="examples/pipeline_dsl/spec_plan_runner.py",
        support_boundary="interactive runtime-boundary reference without workflow proof status",
    ),
)


DATA_PLATFORM_PAYLOAD_EXAMPLE_PATHS = _catalog_paths(
    subject="data_platform",
    proof_kind="payload",
    e2e_opt_in=False,
)

DATA_PLATFORM_EXIT_CODE_EXAMPLE_PATHS = _catalog_paths(
    subject="data_platform",
    proof_kind="exit-code",
)

DATA_PLATFORM_RUNNABLE_EXAMPLE_PATHS = _catalog_paths(
    subject="data_platform",
    data_platform_workflow=True,
)

DATA_PLATFORM_SPEC_SOURCE_PATHS = _catalog_paths(
    subject="data_platform",
    proof_kind="spec-source",
)

DATA_PLATFORM_E2E_EXAMPLE_PATH = _single_catalog_path(subject="data_platform", e2e_opt_in=True)

PUBLIC_PAYLOAD_EXAMPLE_PATHS = _catalog_paths(proof_kind="payload")

PUBLIC_EXIT_CODE_EXAMPLE_PATHS = _catalog_paths(proof_kind="exit-code")

PUBLIC_SPEC_SOURCE_PATHS = _catalog_paths(proof_kind="spec-source")

DATA_PLATFORM_PUBLIC_EXAMPLE_PATHS = _catalog_paths(subject="data_platform")

PUBLIC_EXAMPLE_PATHS = _catalog_paths()

DEFAULT_EXAMPLE_PATHS = _catalog_paths(default_sweep=True)

PUBLIC_NOTEBOOK_PATHS = _notebook_paths()

PUBLIC_NOTEBOOK_REFERENCE_EXAMPLE_PATHS = _notebook_reference_example_paths()
