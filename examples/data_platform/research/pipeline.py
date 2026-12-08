"""Research-lake daily bar factors spec source.

Responsibility:
    Derive the research lake's daily bar factors from the archive lake's verified bars, and build
    the daily pipeline that runs the derivation.
Usage:
    Import the spec builder from the projection helpers; Dagster runs the step through the
    examples' code location. The settings are read when the step runs, never at import.
Boundary:
    The derivation and its pipeline only; DuckLake's transaction and partition semantics stay in
    ``di_effect_data.io.storage.ducklake``, the archive's contract and its checks in
    ``di_effect_data.io.storage.archive``.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Mapping
from datetime import date
from pathlib import Path

from attrs import frozen

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.layout import MANIFEST
from di_effect_data.io.storage.archive.layout import partition_name
from di_effect_data.io.storage.archive.manifest import PartitionEntry
from di_effect_data.io.storage.archive.manifest import check_manifest
from di_effect_data.io.storage.archive.manifest import read_manifest
from di_effect_data.io.storage.archive.reconcile import partition_finding
from di_effect_data.io.storage.ducklake import DuckLakeCommit
from di_effect_data.io.storage.ducklake import connect_ducklake
from di_effect_data.io.storage.ducklake import replace_ducklake_partitions
from di_effect_data.io.storage.ducklake import run_ducklake_transaction
from di_effect_data.io.storage.ducklake import write_ducklake_dataset
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_stdlib.config.env import require_env

# isort: split
from examples.data_platform.archive.pipeline import BARS_ARCHIVE
from examples.data_platform.archive.pipeline import BARS_DATASET_ID
from examples.data_platform.archive.pipeline import ENV_ROOT

# ============================================================================
# Types and Constants
# ============================================================================

# Raise it when the derivation below changes: the next run recomputes every listed day, and the
# rows of the earlier version stay readable at the snapshots before that run.
FACTOR_VERSION = "1"
FACTORS_DATASET = "bar_factors_daily"
FACTORS_DATASET_ID = "ds://research/bar_factors_daily"
# Cron in UTC, after the archive's reconciliation at 01:30, so a day it unlists that night is not
# derived.
FACTORS_SCHEDULE = "0 2 * * *"

ENV_CATALOG = "DI_EFFECT_DUCKLAKE_CATALOG"
ENV_DATA = "DI_EFFECT_DUCKLAKE_DATA"

_ALIAS = "lake"
# One day's factors over its listed files: one row per instrument. Its parameters are the day, the
# manifest's checksum, the factor version, and the list of files.
_DAY_FACTORS = """
SELECT CAST(? AS DATE) AS dt, instrument, ret, volatility, volume, amount, vwap,
       (ret - avg(ret) OVER ()) / nullif(stddev_samp(ret) OVER (), 0) AS zscore,
       CAST(? AS VARCHAR) AS source_checksum, CAST(? AS VARCHAR) AS factor_version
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
        FROM read_parquet(?, hive_partitioning = false)
    )
    GROUP BY instrument
)
"""


@frozen
class ResearchSettings:
    """Where the archive is, and the DuckLake catalog the factors are written to."""

    archive_root: Path
    catalog: str
    data_path: str

    @classmethod
    def from_environ(cls, environ: Mapping[str, str] | None = None) -> "ResearchSettings":
        """Read every setting from the environment; a missing one fails naming its variable."""
        values = os.environ if environ is None else environ

        def required(key: str) -> str:
            return str(require_env(key, environ=values, case_insensitive=False))

        return cls(
            archive_root=Path(required(ENV_ROOT)),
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
    """Derive every listed day whose source or factor version changed, in one retried transaction.

    Returns:
        What the committed transaction wrote, and how many attempts it took.
    """
    connection: DynamicValue = connect_ducklake(
        catalog=settings.catalog, data_path=settings.data_path, alias=_ALIAS
    )
    try:
        return run_ducklake_transaction(
            connection,
            lambda lake: derive_bar_factors(
                lake, settings.archive_root, dataset=dataset, version=version
            ),
            alias=_ALIAS,
        )
    finally:
        connection.close()


def derive_bar_factors(
    connection: object,
    archive_root: Path,
    *,
    dataset: str = FACTORS_DATASET,
    version: str = FACTOR_VERSION,
) -> FactorWrite:
    """Write the factors of every listed day whose checksum or version differs from the dataset's.

    It runs inside the transaction its caller holds, as ``run_ducklake_transaction`` provides: it
    reads what the dataset holds, checks and derives the chosen days, and replaces them. Replacing
    deletes before it inserts, so of two overlapping runs DuckLake refuses one commit, and that run
    derives again from what the other wrote.

    Raises:
        ArchiveError: The archive has no manifest or another declaration's, or a chosen day fails
            the archive's partition check; nothing has been written.
        ValueError: ``dataset`` is not a plain identifier.
    """
    if not (dataset.isascii() and dataset.isidentifier()):
        raise ValueError(f"dataset must be a plain identifier, not {dataset!r}")
    lake: DynamicValue = connection
    manifest = read_manifest(archive_root / BARS_ARCHIVE.name / MANIFEST)
    if manifest is None:
        raise ArchiveError(
            f"{BARS_ARCHIVE.name}: no manifest under the archive root; nothing has been exported"
            " there, or the root is not the archive's"
        )
    check_manifest(manifest, BARS_ARCHIVE)
    exists = bool(
        lake.execute(
            "SELECT count(*) FROM duckdb_tables()"
            " WHERE database_name = ? AND schema_name = 'main' AND table_name = ?",
            [_ALIAS, dataset],
        ).fetchall()[0][0]
    )
    held = _held(lake, dataset) if exists else {}
    chosen: dict[date, PartitionEntry] = {}
    for key, entry in sorted(manifest.partitions.items()):
        day = date.fromisoformat(key)
        if held.get(day) != {(entry.checksum, version)}:
            chosen[day] = entry
    if not chosen:
        return FactorWrite(days=(), rows=0)
    for day, entry in chosen.items():
        finding = partition_finding(BARS_ARCHIVE, archive_root, day, entry)
        if finding is not None:
            raise ArchiveError(f"bars {day.isoformat()} {finding.kind}: {finding.detail}")
    rows = _factors(lake, archive_root, chosen, version)
    days = tuple(chosen)
    if exists:
        written = replace_ducklake_partitions(
            lake, dataset, rows, column="dt", values=days, alias=_ALIAS
        )
    else:
        written = write_ducklake_dataset(lake, dataset, rows, mode="replace", alias=_ALIAS)
    return FactorWrite(days=days, rows=written)


def build_bar_factors_spec() -> PipelineSpec:
    """Build the daily pipeline that derives the bar factors from the archive."""

    @step(name="derive_bar_factors", inputs=(BARS_DATASET_ID,), outputs=(FACTORS_DATASET_ID,))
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


def _held(lake: DynamicValue, dataset: str) -> dict[date, set[tuple[str, str]]]:
    """Return, for each day the dataset holds, the checksums and versions its rows record."""
    held: dict[date, set[tuple[str, str]]] = {}
    rows = lake.execute(
        f"SELECT DISTINCT dt, source_checksum, factor_version FROM {_ALIAS}.{dataset}"  # noqa: S608 - a checked identifier
    ).fetchall()
    for day, checksum, version in rows:
        held.setdefault(day, set()).add((checksum, version))
    return held


def _factors(
    lake: DynamicValue,
    archive_root: Path,
    chosen: Mapping[date, PartitionEntry],
    version: str,
) -> object:
    """Derive the chosen days' factors with DuckDB, as one Arrow table."""
    parameters: list[object] = []
    for day, entry in chosen.items():
        directory = archive_root / BARS_ARCHIVE.name / partition_name(BARS_ARCHIVE, day)
        files = [str(directory / item.path) for item in entry.files]
        parameters += [day, entry.checksum, version, files]
    statement = " UNION ALL ".join(f"({_DAY_FACTORS})" for _ in chosen)
    return lake.sql(statement, params=parameters).to_arrow_table()


def _catalog_metadata() -> dict[str, object]:
    """Return the catalog metadata of the pipeline.

    The step reads and writes through the archive and DuckLake packages itself, so it declares no
    connector metadata for the kit to run.
    """
    return {
        "catalog.name": "research_bar_factors",
        "catalog.owner": "data-platform",
        "dataset.id": FACTORS_DATASET_ID,
        "ownership.team": "data-platform",
        "release.version": "2026.12",
    }
