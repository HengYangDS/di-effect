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
from collections.abc import Sequence
from datetime import date

from attrs import evolve
from attrs import frozen

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_data.io.storage.ducklake import DuckLakeCommit
from di_effect_data.io.storage.ducklake import connect_ducklake
from di_effect_data.io.storage.ducklake import list_ducklake_snapshots
from di_effect_data.io.storage.ducklake import run_ducklake_transaction
from di_effect_data.io.storage.lakehouse.dataset import LakeColumn
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.export import ManifestRevision
from di_effect_data.io.storage.lakehouse.export import exported_day_stamp
from di_effect_data.io.storage.lakehouse.export import lake_export_manifest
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
        LakeColumn("source_catalog", "string"),
        LakeColumn("source_snapshot", "integer"),
        LakeColumn("source_digest", "string"),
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
# Curated bars one transaction derives at once. A run's peak memory grows about 0.14 GB per million
# bars (measured 2026-12-24: 60 million bars, 8.3 GB), so one batch stays near 3 GB. The budget
# is set when a run plans its batches; a day re-exported larger meanwhile may exceed it.
BATCH_BARS = 20_000_000
# One day's factors over the curated bars of that day: one row per instrument. Its parameters are
# the day, the catalog and snapshot the run read, the day's manifest fingerprint, the factor
# version, and the day again.
_DAY_FACTORS = f"""
SELECT CAST(? AS DATE) AS dt, instrument, ret, volatility, volume, amount, vwap,
       (ret - avg(ret) OVER ()) / nullif(stddev_samp(ret) OVER (), 0) AS zscore,
       CAST(? AS VARCHAR) AS source_catalog, CAST(? AS BIGINT) AS source_snapshot,
       CAST(? AS VARCHAR) AS source_digest, CAST(? AS VARCHAR) AS factor_version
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
        WHERE {BARS_LAKE.partition_column} = CAST(? AS DATE)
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
    """What the job, or one transaction of it, wrote.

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
    batch_bars: int = BATCH_BARS,
) -> DuckLakeCommit[FactorWrite]:
    """Derive each listed day whose source digest or version changed, in batches of days.

    Each batch is derived and written in its own retried transaction, so the memory of one
    transaction is bounded by one batch. A batch that fails leaves the batches before it committed.

    Returns:
        Every day written, oldest first, the rows written, and the attempts summed over the
        batches: one per batch when none conflicted, zero when every listed day was current.
    """
    if isinstance(batch_bars, bool) or not isinstance(batch_bars, int) or batch_bars < 1:
        raise ValueError("batch_bars must be a positive integer")
    connection: DynamicValue = connect_ducklake(
        catalog=settings.catalog, data_path=settings.data_path, alias=_ALIAS
    )
    try:
        days: list[date] = []
        rows = 0
        attempts = 0
        for batch in _batches(connection, dataset=dataset, version=version, batch_bars=batch_bars):
            commit = run_ducklake_transaction(
                connection,
                lambda lake, batch=batch: derive_bar_factors(
                    lake, dataset=dataset, version=version, days=batch
                ),
                alias=_ALIAS,
            )
            days.extend(commit.value.days)
            rows += commit.value.rows
            attempts += commit.attempts
        return DuckLakeCommit(value=FactorWrite(days=tuple(days), rows=rows), attempts=attempts)
    finally:
        connection.close()


def derive_bar_factors(
    connection: object,
    *,
    dataset: str = FACTORS_DATASET,
    version: str = FACTOR_VERSION,
    days: Sequence[date] | None = None,
) -> FactorWrite:
    """Write the factors of the chosen listed days, or only of the given days among them.

    It runs inside the transaction its caller holds, as ``run_ducklake_transaction`` provides: it
    reads the export manifest, the catalog snapshot it reads at and what the factor dataset
    records, verifies each chosen day's lake rows against the manifest's latest revision, derives
    the chosen days from the curated table, and replaces them in the research namespace. Each row
    records the input pin vector (the catalog alias and the snapshot read), the day's source
    digest and the factor version. A snapshot that advanced without changing a listed day's
    digest recomputes nothing. Replacing deletes before it inserts, so of two overlapping runs
    DuckLake refuses one commit, and that run derives again from what the other wrote. Given
    ``days``, it takes only those of them that still differ, so a batch another run wrote is
    skipped.

    Raises:
        LakeError: The catalog has no export manifest, or a chosen day's lake rows do not stamp as
            the manifest's latest revision for the day; nothing has been written.
        ValueError: ``dataset`` is not a plain identifier.
    """
    factors = evolve(FACTORS_LAKE, name=dataset)
    lake: DynamicValue = connection
    revisions = _latest_revisions(lake)
    if days is not None:
        revisions = {day: revisions[day] for day in days if day in revisions}
    if not revisions:
        return FactorWrite(days=(), rows=0)
    held = _held(lake, factors) if _exists(lake, factors) else {}
    chosen = _chosen(revisions, held, version)
    if not chosen:
        return FactorWrite(days=(), rows=0)
    for day, revision in chosen.items():
        _check_day(lake, day, revision)
    rows = _factors(lake, chosen, _input_snapshot(lake), version)
    days = tuple(sorted(chosen))
    written = replace_research_partitions(lake, factors, rows, days=days, alias=_ALIAS)
    return FactorWrite(days=days, rows=written)


def build_bar_factors_spec() -> PipelineSpec:
    """Build the daily pipeline that derives the bar factors from the curated lake."""

    @step(
        name="derive_bar_factors",
        inputs=(BARS_LAKE_DATASET_ID,),
        outputs=(FACTORS_DATASET_ID,),
    )
    def _derive_bar_factors(_bars: object = None) -> None:
        # Dagster hands each step the outputs of the steps that it depends on.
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


def _batches(
    lake: DynamicValue, *, dataset: str, version: str, batch_bars: int
) -> list[tuple[date, ...]]:
    """Return the listed days a run writes, in day order, grouped into batches by their bars."""
    factors = evolve(FACTORS_LAKE, name=dataset)
    revisions = _latest_revisions(lake)
    if not revisions:
        return []
    held = _held(lake, factors) if _exists(lake, factors) else {}
    chosen = {day: revision.rows for day, revision in _chosen(revisions, held, version).items()}
    return _batch_days(chosen, batch_bars)


def _chosen(
    revisions: Mapping[date, ManifestRevision],
    held: Mapping[date, set[tuple[str, str]]],
    version: str,
) -> dict[date, ManifestRevision]:
    """Return the listed days whose held digest and version differ from the latest revision."""
    return {
        day: revision
        for day, revision in revisions.items()
        if held.get(day) != {(revision.fingerprint, version)}
    }


def _batch_days(chosen: Mapping[date, int], batch_bars: int) -> list[tuple[date, ...]]:
    """Group chosen days, in the order given, into batches whose bars fit the budget.

    A day whose bars exceed the budget is a batch of its own.
    """
    batches: list[list[date]] = []
    bars = 0
    for day, rows in chosen.items():
        if not batches or bars + rows > batch_bars:
            batches.append([])
            bars = 0
        batches[-1].append(day)
        bars += rows
    return [tuple(batch) for batch in batches]


def _latest_revisions(lake: DynamicValue) -> dict[date, ManifestRevision]:
    """Return the curated bars table's latest manifest revision per listed day, in day order."""
    latest: dict[date, ManifestRevision] = {}
    for revision in lake_export_manifest(lake, BARS_LAKE, alias=_ALIAS):
        latest[revision.partition_day] = revision
    return dict(sorted(latest.items()))


def _exists(lake: DynamicValue, factors: LakeDataset) -> bool:
    """Return whether the factor dataset's table exists in the lake catalog."""
    rows = lake.sql(
        "SELECT count(*) FROM duckdb_tables()"
        f" WHERE database_name = '{_ALIAS}' AND schema_name = '{factors.namespace}'"
        f" AND table_name = '{factors.name}'"
    ).fetchall()
    return bool(rows[0][0])


def _held(lake: DynamicValue, factors: LakeDataset) -> dict[date, set[tuple[str, str]]]:
    """Return, for each day the factor dataset holds, the digest and version its rows record."""
    held: dict[date, set[tuple[str, str]]] = {}
    rows = lake.sql(
        f"SELECT DISTINCT dt, source_digest, factor_version FROM {_ALIAS}.{factors.qualified}"
    ).fetchall()
    for day, digest, version in rows:
        held.setdefault(day, set()).add((str(digest), str(version)))
    return held


def _input_snapshot(lake: DynamicValue) -> int:
    """Return the catalog snapshot the transaction reads at, the snapshot of its input pin."""
    snapshots = list_ducklake_snapshots(lake, alias=_ALIAS)
    if not snapshots:
        raise LakeError(f"{_ALIAS}: the catalog holds no snapshot")
    return snapshots[-1].snapshot_id


def _check_day(lake: DynamicValue, day: date, revision: ManifestRevision) -> None:
    """Require a chosen day's curated lake rows to stamp as the manifest's latest revision."""
    stamp = exported_day_stamp(lake, BARS_LAKE, day, alias=_ALIAS)
    expected = revision.stamp()
    if stamp != expected:
        raise LakeError(
            f"{BARS_LAKE.qualified} {day.isoformat()}: the lake rows read as {stamp},"
            f" the manifest holds {expected}; the factors are not written"
        )


def _factors(
    lake: DynamicValue,
    chosen: Mapping[date, ManifestRevision],
    snapshot: int,
    version: str,
) -> object:
    """Derive the chosen days' factors with DuckDB over the curated table, as one Arrow table."""
    parameters: list[object] = []
    for day, revision in chosen.items():
        parameters += [day, _ALIAS, snapshot, revision.fingerprint, version, day]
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
