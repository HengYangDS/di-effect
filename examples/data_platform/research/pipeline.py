"""Research-lake daily bar factors spec source.

Responsibility:
    Derive the research lake's daily bar factors from the curated lake's verified bars, and build
    the daily pipeline that runs the derivation.
Usage:
    Import the spec builder from the projection helpers; Dagster runs the step through the
    examples' code location. The settings are read when the step runs, never at import.
Boundary:
    The derivation and its pipeline only; DuckLake's transaction and partition semantics stay in
    ``di_effect_data.io.storage.ducklake``, the lakehouse contract and its stamps in
    ``di_effect_data.io.storage.lakehouse``.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Mapping
from datetime import date

from attrs import evolve
from attrs import frozen

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_data.io.storage.ducklake import DuckLakeCommit
from di_effect_data.io.storage.ducklake import connect_ducklake
from di_effect_data.io.storage.ducklake import run_ducklake_transaction
from di_effect_data.io.storage.lakehouse._duckdb import fetch
from di_effect_data.io.storage.lakehouse._duckdb import table_exists
from di_effect_data.io.storage.lakehouse._sql import date_literal
from di_effect_data.io.storage.lakehouse._sql import quoted
from di_effect_data.io.storage.lakehouse.dataset import LakeColumn
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.encoding import duckdb_stamp
from di_effect_data.io.storage.lakehouse.export import MANIFEST_SELECT
from di_effect_data.io.storage.lakehouse.export import MANIFEST_TABLE
from di_effect_data.io.storage.lakehouse.export import ManifestRevision
from di_effect_data.io.storage.lakehouse.export import apply_write_discipline
from di_effect_data.io.storage.lakehouse.research import replace_research_partitions
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_stdlib.config.env import require_env

# isort: split
from examples.data_platform.lakehouse.pipeline import BARS_LAKE
from examples.data_platform.lakehouse.pipeline import BARS_LAKE_DATASET_ID

# ============================================================================
# Types and Constants
# ============================================================================

# Raise it when the derivation below changes: the next run recomputes every listed day, and the
# rows of the earlier version stay readable at the snapshots before that run.
FACTOR_VERSION = "1"
FACTORS_DATASET = "bar_factors_daily"
FACTORS_DATASET_ID = "ds://research/bar_factors_daily"
FACTORS_LAKE = LakeDataset(
    name=FACTORS_DATASET,
    namespace="research",
    partition_column="dt",
    columns=(
        LakeColumn("dt", "date"),
        LakeColumn("instrument", "string"),
        LakeColumn("ret", "double", scale=6),
        LakeColumn("volatility", "double", scale=6),
        LakeColumn("volume", "integer"),
        LakeColumn("amount", "double", scale=2),
        LakeColumn("vwap", "double", scale=6),
        LakeColumn("zscore", "double", scale=6),
        LakeColumn("source_revision", "integer"),
        LakeColumn("source_fingerprint", "string"),
        LakeColumn("factor_version", "string"),
    ),
    order=("instrument",),
    watermark="dt",
    time_zone="Asia/Shanghai",
)
# Cron in UTC, after the lake export at 00:30, so a day the export committed is derived the same
# morning.
FACTORS_SCHEDULE = "0 2 * * *"

ENV_CATALOG = "DI_EFFECT_DUCKLAKE_CATALOG"
ENV_DATA = "DI_EFFECT_DUCKLAKE_DATA"

_ALIAS = "lake"
# One day's factors over the curated bars of that day: one row per instrument. Its parameters are
# the day, the manifest revision and fingerprint, the factor version, and the day again.
_DAY_FACTORS = f"""
SELECT CAST(? AS DATE) AS dt, instrument, ret, volatility, volume, amount, vwap,
       (ret - avg(ret) OVER ()) / nullif(stddev_samp(ret) OVER (), 0) AS zscore,
       CAST(? AS BIGINT) AS source_revision, CAST(? AS VARCHAR) AS source_fingerprint,
       CAST(? AS VARCHAR) AS factor_version
FROM (
    SELECT instrument,
           arg_max(close, ts) / arg_min(open, ts) - 1 AS ret,
           sqrt(sum(log_return * log_return)) AS volatility,
           CAST(sum(volume) AS BIGINT) AS volume,
           sum(amount) AS amount,
           sum(amount) / nullif(sum(volume), 0) AS vwap
    FROM (
        SELECT instrument, ts, open, close, volume, amount,
               ln(close / lag(close) OVER (PARTITION BY instrument ORDER BY ts)) AS log_return
        FROM {_ALIAS}.{BARS_LAKE.qualified}
        WHERE {quoted(BARS_LAKE.partition_column)} = CAST(? AS DATE)
    )
    GROUP BY instrument
)
"""


@frozen
class ResearchSettings:
    """The DuckLake catalog the factors are read from and written to."""

    catalog: str
    data_path: str

    @classmethod
    def from_environ(cls, environ: Mapping[str, str] | None = None) -> ResearchSettings:
        """Read every setting from the environment; a missing one fails naming its variable."""
        values = os.environ if environ is None else environ

        def required(key: str) -> str:
            return str(require_env(key, environ=values, case_insensitive=False))

        return cls(
            catalog=required(ENV_CATALOG),
            data_path=required(ENV_DATA),
        )


@frozen
class FactorWrite:
    """What one transaction of the job wrote.

    Attributes:
        days: The days it wrote, oldest first; empty when every listed day was current.
        rows: The factor rows it wrote.
    """

    days: tuple[date, ...]
    rows: int


# ============================================================================
# Public API
# ============================================================================


def run_bar_factors(
    settings: ResearchSettings,
    *,
    dataset: str = FACTORS_DATASET,
    version: str = FACTOR_VERSION,
) -> DuckLakeCommit[FactorWrite]:
    """Derive each listed day whose source or version changed, in one retried transaction.

    Returns:
        What the committed transaction wrote, and how many attempts it took.
    """
    connection: DynamicValue = connect_ducklake(
        catalog=settings.catalog, data_path=settings.data_path, alias=_ALIAS
    )
    try:
        apply_write_discipline(connection, alias=_ALIAS)
        return run_ducklake_transaction(
            connection,
            lambda lake: derive_bar_factors(lake, dataset=dataset, version=version),
            alias=_ALIAS,
        )
    finally:
        connection.close()


def derive_bar_factors(
    connection: object,
    *,
    dataset: str = FACTORS_DATASET,
    version: str = FACTOR_VERSION,
) -> FactorWrite:
    """Write the factors of every listed day whose lake revision or version differs.

    It runs inside the transaction its caller holds, as ``run_ducklake_transaction`` provides: it
    reads the export manifest and what the factor dataset records, verifies each chosen day's lake
    rows against the manifest's latest revision, derives the chosen days from the curated table,
    and replaces them in the research namespace. Replacing deletes before it inserts, so of two
    overlapping runs DuckLake refuses one commit, and that run derives again from what the other
    wrote.

    Raises:
        LakeError: The catalog has no export manifest, or a chosen day's lake rows do not stamp as
            the manifest's latest revision for the day; nothing has been written.
        ValueError: ``dataset`` is not a plain identifier.
    """
    factors = evolve(FACTORS_LAKE, name=dataset)
    lake: DynamicValue = connection
    if not table_exists(lake, MANIFEST_TABLE, alias=_ALIAS):
        raise LakeError(
            "lake: the catalog holds no lake_export_manifest; the curated bars have not been"
            " exported"
        )
    revisions = _latest_revisions(lake)
    if not revisions:
        return FactorWrite(days=(), rows=0)
    exists = table_exists(lake, factors.name, alias=_ALIAS, schema=factors.namespace)
    held = _held(lake, factors) if exists else {}
    chosen = {
        day: revision
        for day, revision in revisions.items()
        if held.get(day) != {(revision.revision, revision.fingerprint, version)}
    }
    if not chosen:
        return FactorWrite(days=(), rows=0)
    for day, revision in chosen.items():
        _check_day(lake, day, revision)
    rows = _factors(lake, chosen, version)
    days = tuple(chosen)
    written = replace_research_partitions(lake, factors, rows, days=days, alias=_ALIAS)
    return FactorWrite(days=days, rows=written)


def build_bar_factors_spec() -> PipelineSpec:
    """Build the daily pipeline that derives the bar factors from the curated lake."""

    @step(
        name="derive_bar_factors",
        inputs=(BARS_LAKE_DATASET_ID,),
        outputs=(FACTORS_DATASET_ID,),
    )
    def _derive_bar_factors() -> None:
        run_bar_factors(ResearchSettings.from_environ())

    return (
        pipeline("research_bar_factors", metadata=_catalog_metadata())
        .schedule(FACTORS_SCHEDULE)
        .steps(_derive_bar_factors)
        .build()
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _latest_revisions(lake: DynamicValue) -> dict[date, ManifestRevision]:
    """Return the curated bars table's latest manifest revision per listed day, in day order."""
    rows = fetch(
        lake,
        f"SELECT {MANIFEST_SELECT} FROM {_ALIAS}.{MANIFEST_TABLE}"  # noqa: S608
        " WHERE dataset = ? ORDER BY partition_day, revision",
        (BARS_LAKE.qualified,),
    )
    latest: dict[date, ManifestRevision] = {}
    for row in rows:
        revision = ManifestRevision.from_row(row)
        latest[revision.partition_day] = revision
    return dict(sorted(latest.items()))


def _held(lake: DynamicValue, factors: LakeDataset) -> dict[date, set[tuple[int, str, str]]]:
    """Return, for each day the factor dataset holds, the sources and versions its rows record."""
    held: dict[date, set[tuple[int, str, str]]] = {}
    rows = fetch(
        lake,
        f"SELECT DISTINCT dt, source_revision, source_fingerprint, factor_version"  # noqa: S608
        f" FROM {_ALIAS}.{factors.qualified}",
    )
    for day, revision, fingerprint, version in rows:
        held.setdefault(day, set()).add((int(revision), str(fingerprint), str(version)))
    return held


def _check_day(lake: DynamicValue, day: date, revision: ManifestRevision) -> None:
    """Require a chosen day's curated lake rows to stamp as the manifest's latest revision."""
    partition = (
        f"SELECT * FROM {_ALIAS}.{BARS_LAKE.qualified}"  # noqa: S608
        f" WHERE {quoted(BARS_LAKE.partition_column)} = {date_literal(day)}"
    )
    stamp = duckdb_stamp(lake, BARS_LAKE, f"({partition})")
    expected = revision.stamp()
    if stamp != expected:
        raise LakeError(
            f"{BARS_LAKE.qualified} {day.isoformat()}: the lake rows read as {stamp},"
            f" the manifest holds {expected}; the factors are not written"
        )


def _factors(
    lake: DynamicValue,
    chosen: Mapping[date, ManifestRevision],
    version: str,
) -> object:
    """Derive the chosen days' factors with DuckDB over the curated table, as one Arrow table."""
    parameters: list[object] = []
    for day, revision in chosen.items():
        parameters += [day, revision.revision, revision.fingerprint, version, day]
    statement = " UNION ALL ".join(f"({_DAY_FACTORS})" for _ in chosen)
    return lake.sql(statement, params=parameters).to_arrow_table()


def _catalog_metadata() -> dict[str, object]:
    """Return the catalog metadata of the pipeline.

    The step reads and writes through the lakehouse and DuckLake packages itself, so it declares
    no connector metadata for the kit to run.
    """
    return {
        "catalog.name": "research_bar_factors",
        "catalog.owner": "data-platform",
        "dataset.id": FACTORS_DATASET_ID,
        "ownership.team": "data-platform",
        "release.version": "2026.12",
    }
