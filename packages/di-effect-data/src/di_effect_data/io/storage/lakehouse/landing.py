"""Lakehouse raw ODS landing.

Responsibility: Land one day's rows from a raw ODS object into a ``raw`` DuckLake table, replacing
that day's partition and appending a manifest revision keyed by the source object's fingerprint,
so a repeated landing of the same object writes nothing.
Usage: Call ``land_raw_ods`` with a DuckDB connection that already has the lake catalog attached, a
``raw`` declaration, the object's rows in source types, the day and the object's fingerprint;
``lake_raw_manifest`` reads the revisions recorded for a declaration.
Boundary: No object-store access or row conversion from the object's format (the caller fetches
and converts the object); no write to another day or another namespace.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from datetime import date
from datetime import datetime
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
from di_effect_data.io.storage.lakehouse._sql import quoted
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.dataset import plain_identifier
from di_effect_data.io.storage.lakehouse.dataset import require_namespace
from di_effect_data.io.storage.lakehouse.encoding import check_order_key
from di_effect_data.io.storage.lakehouse.encoding import duckdb_converted_sql
from di_effect_data.io.storage.lakehouse.encoding import duckdb_stamp
from di_effect_data.io.storage.lakehouse.export import DEFAULT_EXPIRY
from di_effect_data.io.storage.lakehouse.export import apply_write_discipline

# ============================================================================
# Types and Constants
# ============================================================================

RAW_MANIFEST_TABLE = "lake_raw_manifest"

_RAW_MANIFEST_COLUMNS: tuple[tuple[str, str], ...] = (
    ("dataset", "VARCHAR"),
    ("partition_day", "DATE"),
    ("revision", "BIGINT"),
    ("rows", "BIGINT"),
    ("fingerprint", "VARCHAR"),
)
_RAW_MANIFEST_SELECT = ", ".join(name for name, _ in _RAW_MANIFEST_COLUMNS)


@frozen
class RawLanding:
    """What one raw landing did.

    Attributes:
        written: Whether the day was replaced and a revision appended.
        revision: The latest revision of the day after the landing.
        rows: The rows written; zero when the fingerprint already matched.
    """

    written: bool
    revision: int
    rows: int


@frozen
class RawManifestRevision:
    """One appended revision of the raw ODS manifest.

    Attributes:
        dataset: The qualified name of the landed table.
        partition_day: The trading day the revision stamps.
        revision: The day's revision number, starting at 1.
        rows: The day's row count.
        fingerprint: The source object's fingerprint.
    """

    dataset: str
    partition_day: date
    revision: int
    rows: int
    fingerprint: str

    @classmethod
    def from_row(cls, row: Sequence[object]) -> RawManifestRevision:
        """Return one raw manifest row, selected as the manifest columns are ordered."""
        dataset, partition_day, revision, rows, fingerprint = row
        return cls(
            dataset=str(dataset),
            partition_day=cast("date", partition_day),
            revision=cast("int", revision),
            rows=cast("int", rows),
            fingerprint=str(fingerprint),
        )


# ============================================================================
# Public API
# ============================================================================


def land_raw_ods(
    connection: object,
    dataset: LakeDataset,
    data: object,
    *,
    day: date,
    fingerprint: str,
    alias: str = "lake",
    expiry: str = DEFAULT_EXPIRY,
) -> RawLanding:
    """Land one day's rows of a raw ODS object into a ``raw`` lake table.

    In one DuckLake transaction, the manifest table and the raw table are created when absent, and
    the day's rows are validated. A landing whose fingerprint equals the day's latest manifest
    revision writes nothing. Otherwise the write discipline is applied, the day's old rows are
    deleted, the new rows inserted, the written partition verified against the landing's stamp,
    and the next manifest revision appended.

    Args:
        connection: An open DuckDB connection with the lake catalog attached, in no transaction.
        dataset: The table's declaration; it must be in the ``raw`` namespace.
        data: The day's rows in the source's types, registerable on DuckDB.
        day: The trading day the rows belong to; every row is in it.
        fingerprint: The landed object's non-empty fingerprint.
        alias: The name the lake catalog is attached under.
        expiry: The DuckLake ``expire_older_than`` interval the discipline sets.

    Returns:
        The revision, and the rows written, of the landing.

    Raises:
        LakeError: The declaration is not in the ``raw`` namespace; the rows include another day
            or no row; or the written lake partition does not stamp as the landing does.
        TypeError: The day is not a date.
        ValueError: The fingerprint is empty, or the alias is invalid.
    """
    require_namespace(dataset, "raw")
    alias = plain_identifier(alias, field="alias")
    if isinstance(day, datetime) or not isinstance(day, date):
        raise TypeError(f"day must be a date, not {day!r}")
    if not isinstance(fingerprint, str) or not fingerprint.strip():
        raise ValueError("fingerprint must be a non-empty string")
    commit = run_ducklake_transaction(
        connection,
        lambda conn: _land_day(
            conn,
            dataset,
            data,
            day=day,
            fingerprint=fingerprint,
            alias=alias,
            expiry=expiry,
        ),
        alias=alias,
    )
    return commit.value


def lake_raw_manifest(
    connection: object,
    dataset: LakeDataset,
    *,
    alias: str = "lake",
) -> tuple[RawManifestRevision, ...]:
    """Return every revision the raw manifest records for ``dataset``, in day and revision order."""
    alias = plain_identifier(alias, field="alias")
    if not table_exists(connection, RAW_MANIFEST_TABLE, alias=alias):
        return ()
    rows = fetch(
        connection,
        f"SELECT {_RAW_MANIFEST_SELECT} FROM {alias}.{RAW_MANIFEST_TABLE}"  # noqa: S608
        " WHERE dataset = ? ORDER BY partition_day, revision",
        (dataset.qualified,),
    )
    return tuple(RawManifestRevision.from_row(row) for row in rows)


# ============================================================================
# Private Helpers
# ============================================================================


def _land_day(
    connection: object,
    dataset: LakeDataset,
    data: object,
    *,
    day: date,
    fingerprint: str,
    alias: str,
    expiry: str,
) -> RawLanding:
    """Land one day in the open transaction; return what the landing wrote."""
    label = f"{dataset.qualified} {day.isoformat()}"
    execute(connection, _manifest_ddl(alias))
    ensure_table(connection, dataset, alias=alias)
    with registered(connection, data, prefix="_lakehouse_raw") as name:
        converted = duckdb_converted_sql(dataset, direction="to_lake", prefix=f"{name}.")
        rows = f"(SELECT {converted} FROM {name})"  # noqa: S608
        check_order_key(connection, dataset, rows, day=day)
        stamp = duckdb_stamp(connection, dataset, rows)
        if stamp.rows == 0:
            raise LakeError(f"{label}: the landing holds no rows")
        outside = count(
            connection,
            f"SELECT count(*) FROM {rows} AS _lakehouse_rows"  # noqa: S608
            f" WHERE {quoted(dataset.partition_column)} IS DISTINCT FROM {date_literal(day)}",
        )
        if outside:
            raise LakeError(f"{label}: the landing returned {outside} rows outside the day")
        latest = _latest_revision(connection, dataset, day, alias=alias)
        if latest is not None and latest.fingerprint == fingerprint:
            return RawLanding(written=False, revision=latest.revision, rows=0)
        apply_write_discipline(connection, alias=alias, expiry=expiry)
        relation = f"{alias}.{dataset.qualified}"
        execute(
            connection,
            f"DELETE FROM {relation}"  # noqa: S608
            f" WHERE {quoted(dataset.partition_column)} = {date_literal(day)}",
        )
        execute(
            connection,
            f"INSERT INTO {relation} SELECT * FROM {rows}",  # noqa: S608
        )
        partition = (
            f"SELECT * FROM {relation}"  # noqa: S608
            f" WHERE {quoted(dataset.partition_column)} = {date_literal(day)}"
        )
        written = duckdb_stamp(connection, dataset, f"({partition})")
        if written != stamp:
            raise LakeError(
                f"{label}: the lake partition reads as {written}, the landing as {stamp}"
            )
        revision = 1 if latest is None else latest.revision + 1
        _append_manifest(
            connection,
            dataset,
            day,
            revision=revision,
            rows=stamp.rows,
            fingerprint=fingerprint,
            alias=alias,
        )
        return RawLanding(written=True, revision=revision, rows=stamp.rows)


def _manifest_ddl(alias: str) -> str:
    """Return the statement that creates the raw manifest table when absent."""
    columns = ", ".join(f'"{name}" {kind}' for name, kind in _RAW_MANIFEST_COLUMNS)
    return f"CREATE TABLE IF NOT EXISTS {alias}.{RAW_MANIFEST_TABLE} ({columns})"


def _latest_revision(
    connection: object,
    dataset: LakeDataset,
    day: date,
    *,
    alias: str,
) -> RawManifestRevision | None:
    """Return the latest raw manifest revision of the day, or ``None`` when never landed."""
    rows = fetch(
        connection,
        f"SELECT {_RAW_MANIFEST_SELECT} FROM {alias}.{RAW_MANIFEST_TABLE}"  # noqa: S608
        " WHERE dataset = ? AND partition_day = ? ORDER BY revision DESC LIMIT 1",
        (dataset.qualified, day),
    )
    return RawManifestRevision.from_row(rows[0]) if rows else None


def _append_manifest(
    connection: object,
    dataset: LakeDataset,
    day: date,
    *,
    revision: int,
    rows: int,
    fingerprint: str,
    alias: str,
) -> None:
    """Append one raw manifest revision row."""
    placeholders = ", ".join("?" for _ in _RAW_MANIFEST_COLUMNS)
    execute(
        connection,
        f"INSERT INTO {alias}.{RAW_MANIFEST_TABLE} VALUES ({placeholders})",  # noqa: S608
        (
            dataset.qualified,
            day,
            revision,
            rows,
            fingerprint,
        ),
    )
