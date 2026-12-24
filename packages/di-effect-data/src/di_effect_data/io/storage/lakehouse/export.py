"""Lakehouse export.

Responsibility: Pull closed trading-day partitions from a warehouse source into a ``curated``
DuckLake table, one transaction per day, appending the manifest row with the partition's stamp and
enforcing the DuckLake write discipline.
Usage: Call ``export_lake`` with a DuckDB connection that already has the lake catalog attached, a
``curated`` declaration and a ``LakeSource``.
Boundary: No catalog or DuckLake extension management; no warehouse dialect (that is the source's);
no delete, update or replacement of lake rows; no writer for the ``raw`` or ``research`` namespace.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Generator
from collections.abc import Mapping
from collections.abc import Sequence
from contextlib import contextmanager
from datetime import date
from typing import Protocol
from typing import cast

from attrs import frozen

from di_effect_data.io.storage.ducklake import run_ducklake_transaction
from di_effect_data.io.storage.lakehouse._duckdb import count
from di_effect_data.io.storage.lakehouse._duckdb import ensure_table
from di_effect_data.io.storage.lakehouse._duckdb import execute
from di_effect_data.io.storage.lakehouse._duckdb import fetch
from di_effect_data.io.storage.lakehouse._duckdb import registered
from di_effect_data.io.storage.lakehouse._duckdb import table_exists
from di_effect_data.io.storage.lakehouse._sql import date_literal
from di_effect_data.io.storage.lakehouse._sql import literal
from di_effect_data.io.storage.lakehouse._sql import quoted
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.dataset import PartitionStamp
from di_effect_data.io.storage.lakehouse.dataset import plain_identifier
from di_effect_data.io.storage.lakehouse.dataset import require_namespace
from di_effect_data.io.storage.lakehouse.encoding import check_order_key
from di_effect_data.io.storage.lakehouse.encoding import duckdb_converted_sql
from di_effect_data.io.storage.lakehouse.encoding import duckdb_row_sql
from di_effect_data.io.storage.lakehouse.encoding import duckdb_stamp

# ============================================================================
# Types and Constants
# ============================================================================

MANIFEST_TABLE = "lake_export_manifest"
DEFAULT_EXPIRY = "3650 days"

_MANIFEST_COLUMNS: tuple[tuple[str, str], ...] = (
    ("dataset", "VARCHAR"),
    ("partition_day", "DATE"),
    ("revision", "BIGINT"),
    ("rows", "BIGINT"),
    ("high_water_mark", "VARCHAR"),
    ("fingerprint", "VARCHAR"),
    ("engine", "VARCHAR"),
    ("engine_version", "VARCHAR"),
)
MANIFEST_SELECT = ", ".join(name for name, _ in _MANIFEST_COLUMNS)


@frozen
class ManifestRevision:
    """One appended manifest revision of a partition.

    Attributes:
        dataset: The exported table's name.
        partition_day: The trading day the revision stamps.
        revision: The partition's revision number, starting at 1.
        rows: The partition's row count.
        high_water_mark: The encoded maximum of the watermark column.
        fingerprint: The lowercase hex MD5 of the partition's lake encoding v1 text.
        engine: The source's engine name.
        engine_version: The source's engine version.
    """

    dataset: str
    partition_day: date
    revision: int
    rows: int
    high_water_mark: str
    fingerprint: str
    engine: str
    engine_version: str

    @classmethod
    def from_row(cls, row: Sequence[object]) -> ManifestRevision:
        """Return one manifest row, selected as ``MANIFEST_SELECT`` orders it."""
        dataset, partition_day, revision, rows, high_water_mark, fingerprint, engine, version = row
        return cls(
            dataset=str(dataset),
            partition_day=cast("date", partition_day),
            revision=cast("int", revision),
            rows=cast("int", rows),
            high_water_mark=str(high_water_mark),
            fingerprint=str(fingerprint),
            engine=str(engine),
            engine_version=str(version),
        )

    def stamp(self) -> PartitionStamp:
        """Return the partition stamp this revision records."""
        return PartitionStamp(
            rows=self.rows,
            high_water_mark=self.high_water_mark,
            fingerprint=self.fingerprint,
        )


class LakeSource(Protocol):
    """A warehouse the lakehouse export pulls closed partitions from."""

    def describe(self) -> Mapping[str, str]:
        """Return the engine and version the manifest records."""
        ...

    def partitions(self, dataset: LakeDataset, through: date) -> Sequence[date]:
        """Return the closed days the warehouse holds, up to and including ``through``."""
        ...

    def fetch(self, dataset: LakeDataset, day: date) -> object:
        """Return one day's rows in the source's own types, registerable on DuckDB."""
        ...


class DaySource(Protocol):
    """A warehouse that returns one day's rows for stamping."""

    def fetch(self, dataset: LakeDataset, day: date) -> object:
        """Return one day's rows in the source's own types, registerable on DuckDB."""
        ...


@frozen
class LakeExport:
    """What one export did.

    Attributes:
        published: The days it published, as a first export or as a new revision.
        unchanged: The days whose source stamp equalled their latest manifest revision.
    """

    published: tuple[date, ...]
    unchanged: tuple[date, ...]


# ============================================================================
# Public API
# ============================================================================


def apply_write_discipline(
    connection: object,
    *,
    alias: str = "lake",
    expiry: str = DEFAULT_EXPIRY,
) -> None:
    """Set the catalog options of the DuckLake write discipline; idempotent without a write.

    Inlining is turned off so exported rows are always written as data files, and expiry is made a
    long global interval because DuckLake has no per-table expiry. An option that already holds its
    value is not set again, so a second writer of a catalog that already carries the discipline
    writes nothing.
    """
    alias = plain_identifier(alias, field="alias")
    if not isinstance(expiry, str) or not expiry.strip():
        raise ValueError("expiry must be a non-empty interval")
    current = _catalog_options(connection, alias=alias)
    for option, value, expression in (
        ("data_inlining_row_limit", "0", "0"),
        ("expire_older_than", expiry, literal(expiry)),
    ):
        if current.get(option) == value:
            continue
        execute(connection, f"CALL {alias}.set_option('{option}', {expression})")


def lake_export_manifest(
    connection: object,
    dataset: LakeDataset,
    *,
    alias: str = "lake",
) -> tuple[ManifestRevision, ...]:
    """Return every revision the manifest records for ``dataset``, in day and revision order.

    Raises:
        LakeError: The catalog holds no export manifest.
    """
    alias = plain_identifier(alias, field="alias")
    if not table_exists(connection, MANIFEST_TABLE, alias=alias):
        raise LakeError(f"{alias}: the catalog holds no {MANIFEST_TABLE}")
    rows = fetch(
        connection,
        f"SELECT {MANIFEST_SELECT} FROM {alias}.{MANIFEST_TABLE}"  # noqa: S608
        " WHERE dataset = ? ORDER BY partition_day, revision",
        (dataset.qualified,),
    )
    return tuple(ManifestRevision.from_row(row) for row in rows)


def exported_day_stamp(
    connection: object,
    dataset: LakeDataset,
    day: date,
    *,
    alias: str = "lake",
) -> PartitionStamp:
    """Return the stamp of one exported day's rows in the lake table."""
    alias = plain_identifier(alias, field="alias")
    return duckdb_stamp(connection, dataset, f"({_partition(dataset, day, alias=alias)})")


def source_day_stamp(
    connection: object,
    dataset: LakeDataset,
    source: DaySource,
    day: date,
) -> PartitionStamp:
    """Return the stamp of one warehouse day's rows as the lake encodes them.

    Raises:
        LakeError: The source returned rows outside the day or a row the lake cannot encode.
    """
    label = f"{dataset.name} {day.isoformat()}"
    with _source_rows(connection, dataset, source, day, label=label) as day_rows:
        return duckdb_stamp(connection, dataset, day_rows)


def export_lake(
    connection: object,
    dataset: LakeDataset,
    source: LakeSource,
    *,
    through: date,
    days: Sequence[date] | None = None,
    alias: str = "lake",
    expiry: str = DEFAULT_EXPIRY,
) -> LakeExport:
    """Export closed trading-day partitions of a warehouse table into the lake.

    Each chosen day commits its data rows and its manifest row in one DuckLake transaction. A day
    whose source stamp equals its latest manifest revision writes nothing; a day whose source
    gained rows under new order keys appends them and a new revision; a day whose exported rows
    the source changed or removed is refused.

    Args:
        connection: An open DuckDB connection with the lake catalog attached, in no transaction.
        dataset: The table's declaration.
        source: The warehouse the partitions are pulled from.
        through: The last closed trading day. No later day is exported.
        days: The days to export, each on or before ``through``; ``None`` exports every closed day
            the source lists.
        alias: The name the lake catalog is attached under.
        expiry: The DuckLake ``expire_older_than`` interval the discipline sets.

    Raises:
        LakeError: The declaration is not in the ``curated`` namespace; the source changed or
            removed exported rows; a day holds no rows, rows outside the day, a null order column
            or a duplicate order key; or the written lake rows do not stamp as the source's rows.
    """
    require_namespace(dataset, "curated")
    alias = plain_identifier(alias, field="alias")
    descriptor = dict(source.describe())
    engine = str(descriptor.get("engine", ""))
    engine_version = str(descriptor.get("version", ""))
    chosen = _chosen_days(dataset, source, through=through, days=days)
    apply_write_discipline(connection, alias=alias, expiry=expiry)
    published: list[date] = []
    unchanged: list[date] = []
    for day in chosen:
        commit = run_ducklake_transaction(
            connection,
            lambda conn, day=day: _export_day(
                conn,
                dataset,
                source,
                day,
                alias=alias,
                engine=engine,
                engine_version=engine_version,
            ),
            alias=alias,
        )
        (published if commit.value else unchanged).append(day)
    return LakeExport(published=tuple(published), unchanged=tuple(unchanged))


# ============================================================================
# Private Helpers
# ============================================================================


def _catalog_options(connection: object, *, alias: str) -> dict[str, str]:
    """Return the catalog's current global option values."""
    rows = fetch(
        connection,
        f"SELECT option_name, value FROM {alias}.options()"  # noqa: S608
        " WHERE scope = 'GLOBAL'",
        refusal=f"duckdb could not read the options of catalog {alias!r}",
    )
    return {str(name): str(value) for name, value in rows}


def _chosen_days(
    dataset: LakeDataset,
    source: LakeSource,
    *,
    through: date,
    days: Sequence[date] | None,
) -> list[date]:
    """Return the days one export handles, in order."""
    if days is not None:
        late = [day.isoformat() for day in days if day > through]
        if late:
            raise LakeError(f"{dataset.name}: {late} are after {through.isoformat()}")
        return sorted(set(days))
    return sorted({day for day in source.partitions(dataset, through) if day <= through})


def _export_day(
    connection: object,
    dataset: LakeDataset,
    source: LakeSource,
    day: date,
    *,
    alias: str,
    engine: str,
    engine_version: str,
) -> bool:
    """Export one day in the open transaction; return whether it wrote a revision."""
    label = f"{dataset.name} {day.isoformat()}"
    execute(connection, _manifest_ddl(alias))
    ensure_table(connection, dataset, alias=alias)
    latest = _latest_revision(connection, dataset, day, alias=alias)
    with _source_rows(connection, dataset, source, day, label=label) as day_rows:
        check_order_key(connection, dataset, day_rows, day=day)
        stamp = duckdb_stamp(connection, dataset, day_rows)
        if stamp.rows == 0:
            raise LakeError(f"{label}: the source holds no rows")
        if latest is not None and latest.stamp() == stamp:
            return False
        partition = _partition(dataset, day, alias=alias)
        written = f"{alias}.{dataset.qualified}"
        if latest is None:
            execute(connection, f"INSERT INTO {written} SELECT * FROM {day_rows}")  # noqa: S608
            _verify(connection, dataset, partition, stamp, label=label)
            _append_manifest(
                connection,
                dataset,
                day,
                revision=1,
                stamp=stamp,
                engine=engine,
                engine_version=engine_version,
                alias=alias,
            )
            return True
        _check_revision(
            connection,
            dataset,
            day_rows,
            partition,
            label=label,
        )
        keys = " AND ".join(f"l.{quoted(name)} = s.{quoted(name)}" for name in dataset.order)
        execute(
            connection,
            f"INSERT INTO {written} SELECT s.* FROM {day_rows} AS s"  # noqa: S608
            f" WHERE NOT EXISTS (SELECT 1 FROM {alias}.{dataset.qualified} AS l"
            f" WHERE l.{quoted(dataset.partition_column)} = {date_literal(day)} AND {keys})",
        )
        _verify(connection, dataset, partition, stamp, label=label)
        _append_manifest(
            connection,
            dataset,
            day,
            revision=latest.revision + 1,
            stamp=stamp,
            engine=engine,
            engine_version=engine_version,
            alias=alias,
        )
        return True


@contextmanager
def _source_rows(
    connection: object,
    dataset: LakeDataset,
    source: DaySource,
    day: date,
    *,
    label: str,
) -> Generator[str]:
    """Register the source's day rows for the block and yield their lake-typed relation."""
    with registered(connection, source.fetch(dataset, day), prefix="_lakehouse_source") as name:
        converted = duckdb_converted_sql(dataset, direction="to_lake", prefix=f"{name}.")
        rows = f"(SELECT {converted} FROM {name})"  # noqa: S608
        outside = count(
            connection,
            f"SELECT count(*) FROM {rows} AS _lakehouse_rows"  # noqa: S608
            f" WHERE {quoted(dataset.partition_column)} IS DISTINCT FROM {date_literal(day)}",
        )
        if outside:
            raise LakeError(f"{label}: the source returned {outside} rows outside the day")
        yield rows


def _manifest_ddl(alias: str) -> str:
    """Return the statement that creates the manifest table when absent."""
    columns = ", ".join(f'"{name}" {kind}' for name, kind in _MANIFEST_COLUMNS)
    return f"CREATE TABLE IF NOT EXISTS {alias}.{MANIFEST_TABLE} ({columns})"


def _latest_revision(
    connection: object,
    dataset: LakeDataset,
    day: date,
    *,
    alias: str,
) -> ManifestRevision | None:
    """Return the latest manifest revision of the day, or ``None`` when it was never exported."""
    rows = fetch(
        connection,
        f"SELECT {MANIFEST_SELECT} FROM {alias}.{MANIFEST_TABLE}"  # noqa: S608
        " WHERE dataset = ? AND partition_day = ? ORDER BY revision DESC LIMIT 1",
        (dataset.qualified, day),
    )
    return ManifestRevision.from_row(rows[0]) if rows else None


def _partition(dataset: LakeDataset, day: date, *, alias: str) -> str:
    """Return the query that reads one day's rows of the lake table."""
    return (
        f"SELECT * FROM {alias}.{dataset.qualified}"  # noqa: S608
        f" WHERE {quoted(dataset.partition_column)} = {date_literal(day)}"
    )


def _check_revision(
    connection: object,
    dataset: LakeDataset,
    day_rows: str,
    partition: str,
    *,
    label: str,
) -> None:
    """Refuse a changed or removed exported row; require the source to have added a row."""
    keys = " AND ".join(f"s.{quoted(name)} = l.{quoted(name)}" for name in dataset.order)
    changed = count(
        connection,
        f"SELECT count(*) FROM ({partition}) AS l WHERE NOT EXISTS"  # noqa: S608
        f" (SELECT 1 FROM {day_rows} AS s WHERE {keys}"
        f" AND {duckdb_row_sql(dataset, prefix='s.')} = {duckdb_row_sql(dataset, prefix='l.')})",
    )
    if changed:
        raise LakeError(
            f"{label}: the source changed or removed {changed} rows of an exported partition;"
            " a closed partition accepts appended rows only"
        )
    added = count(
        connection,
        f"SELECT count(*) FROM {day_rows} AS s WHERE NOT EXISTS"  # noqa: S608
        f" (SELECT 1 FROM ({partition}) AS l WHERE {keys})",
    )
    if not added:
        raise LakeError(f"{label}: the source stamp differs from the manifest but no row was added")


def _verify(
    connection: object,
    dataset: LakeDataset,
    partition: str,
    stamp: PartitionStamp,
    *,
    label: str,
) -> None:
    """Require the written lake partition to stamp as the source's rows do."""
    written = duckdb_stamp(connection, dataset, f"({partition})")
    if written != stamp:
        raise LakeError(f"{label}: the lake partition reads as {written}, the source as {stamp}")


def _append_manifest(
    connection: object,
    dataset: LakeDataset,
    day: date,
    *,
    revision: int,
    stamp: PartitionStamp,
    engine: str,
    engine_version: str,
    alias: str,
) -> None:
    """Append one manifest revision row."""
    placeholders = ", ".join("?" for _ in _MANIFEST_COLUMNS)
    execute(
        connection,
        f"INSERT INTO {alias}.{MANIFEST_TABLE} VALUES ({placeholders})",  # noqa: S608
        (
            dataset.qualified,
            day,
            revision,
            stamp.rows,
            stamp.high_water_mark,
            stamp.fingerprint,
            engine,
            engine_version,
        ),
    )
