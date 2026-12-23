"""One dataset's claims in an append-only lake table.

Responsibility: Append vendor, derived and correction claims, each once under its id, and read every
claim that bears on the given keys.
Usage: Create the table once with ``ensure_claims_table`` and land with ``append_claims``; read a
compare's input with ``read_claims`` at the snapshot that ``publish_verdicts`` is given.
Boundary: Rows as ``build_claim`` and ``build_correction`` return them; no compare and no approval.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable

from di_effect_data.cdc.events.normalize import Row
from di_effect_data.io.storage.ducklake import DuckLakeCommit
from di_effect_data.io.storage.ducklake import run_ducklake_transaction
from di_effect_data.io.storage.lakehouse._duckdb import execute
from di_effect_data.io.storage.lakehouse._duckdb import fetch
from di_effect_data.io.storage.lakehouse._records import INSTANT
from di_effect_data.io.storage.lakehouse._records import append_records
from di_effect_data.io.storage.lakehouse._records import declared
from di_effect_data.io.storage.lakehouse._records import in_stored_form
from di_effect_data.io.storage.lakehouse._records import read_records
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.dataset import plain_identifier
from di_effect_data.io.storage.lakehouse.dataset import table_parts
from di_effect_data.io.storage.lakehouse.export import DEFAULT_EXPIRY
from di_effect_data.io.storage.lakehouse.export import apply_write_discipline

# ============================================================================
# Types and Constants
# ============================================================================

_CLAIM_COLUMNS: tuple[tuple[str, str], ...] = (
    ("claim_id", "VARCHAR"),
    ("dataset", "VARCHAR"),
    ("pk", "VARCHAR"),
    ("source", "VARCHAR"),
    ("source_kind", "VARCHAR"),
    ("content_type", "VARCHAR"),
    ("target", "VARCHAR"),
    ("binding", "VARCHAR"),
    ("payload", "VARCHAR"),
    ("digest", "VARCHAR"),
    ("valid_from", INSTANT),
    ("valid_to", INSTANT),
    ("ingested_at", INSTANT),
    ("known_from", INSTANT),
    ("rule_version", "VARCHAR"),
    ("finality", "VARCHAR"),
    ("submitter", "VARCHAR"),
    ("approver", "VARCHAR"),
    ("reason", "VARCHAR"),
    ("evidence_ref", "VARCHAR"),
    ("before_digest", "VARCHAR"),
    ("after_digest", "VARCHAR"),
    ("idempotency_key", "VARCHAR"),
    ("revokes", "VARCHAR"),
)
# When a claim arrives again its content is the same and these are later.
_ARRIVAL = ("ingested_at", "known_from")

# ============================================================================
# Public API
# ============================================================================


def ensure_claims_table(
    connection: object, table: str, *, alias: str = "lake", expiry: str = DEFAULT_EXPIRY
) -> None:
    """Set the write discipline and create a dataset's claims table, a ``raw.table``, when absent.

    Give each dataset its own table: a publication is refused when a table that its compare read
    has changed. Call it before a check takes its snapshot, as creating a table changes the catalog.

    Raises:
        LakeError: The table is not in the ``raw`` namespace.
    """
    relation = _relation(table, alias)

    def create(lake: object) -> None:
        apply_write_discipline(lake, alias=alias, expiry=expiry)
        execute(lake, f"CREATE SCHEMA IF NOT EXISTS {relation.rsplit('.', 1)[0]}")
        execute(lake, f"CREATE TABLE IF NOT EXISTS {relation} ({declared(_CLAIM_COLUMNS)})")

    run_ducklake_transaction(connection, create, alias=alias)


def append_claims(
    connection: object,
    table: str,
    claims: Iterable[Row],
    *,
    attempts: int = 10,
    alias: str = "lake",
) -> DuckLakeCommit[int]:
    """Append the claims whose ids are not stored yet, all in one commit.

    A stored claim that arrives again keeps its first times. ``known_from`` is the time the platform
    publishes the claim, so give new claims the time of this call.

    Returns:
        How many claims were appended, and how many attempts the commit took.

    Raises:
        LakeError: An id is stored, or given twice, with other content; nothing is appended.
        DuckLakeError: Every commit was refused, or one failed for another reason.
    """
    relation = _relation(table, alias)
    given: dict[object, Row] = {}
    for claim in claims:
        row = in_stored_form(claim, _CLAIM_COLUMNS)
        _require_same(row, given.setdefault(row["claim_id"], row))
    return run_ducklake_transaction(
        connection, lambda lake: _append(lake, relation, given), attempts=attempts, alias=alias
    )


def claim_keys(
    connection: object, table: str, *, snapshot: int | None = None, alias: str = "lake"
) -> list[str]:
    """Return every key that a claim names, in order, at a snapshot or now."""
    source = _source(table, snapshot, alias)
    rows = fetch(connection, f"SELECT DISTINCT pk FROM {source} ORDER BY pk")  # noqa: S608
    return [str(pk) for (pk,) in rows]


def read_claims(
    connection: object,
    table: str,
    pks: Iterable[str],
    *,
    snapshot: int | None = None,
    alias: str = "lake",
) -> list[Row]:
    """Return every claim of the given keys, and each revocation of one of those claims.

    A revocation names the claim that it cancels and may stand under another key. A compare of some
    keys does not see that an idempotency key is used again under the others.

    Args:
        connection: An open DuckDB connection with the lake catalog attached.
        table: The dataset's claims table, a ``raw.table``.
        pks: The keys to read.
        snapshot: The catalog snapshot to read at; the current one when omitted.
        alias: The name the lake catalog is attached under.

    Returns:
        Claims as ``compare_sources`` accepts them, in the order of their ids.
    """
    source = _source(table, snapshot, alias)
    keys = list(pks)
    selected = "pk IN (SELECT unnest(?::VARCHAR[]))"
    return read_records(
        connection,
        _CLAIM_COLUMNS,
        f"FROM {source} WHERE {selected}"  # noqa: S608
        f" OR revokes IN (SELECT claim_id FROM {source} WHERE {selected}) ORDER BY claim_id",
        (keys, keys),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _relation(table: str, alias: str) -> str:
    """Return the full name of a claims table, refusing one outside the ``raw`` namespace."""
    namespace, name = table_parts(table, field="a claims table")
    if namespace != "raw":
        raise LakeError(f"{table}: claims are kept in the raw namespace, not in {namespace!r}")
    return f"{plain_identifier(alias, field='alias')}.{namespace}.{name}"


def _source(table: str, snapshot: int | None, alias: str) -> str:
    pin = "" if snapshot is None else f" AT (VERSION => {int(snapshot)})"
    return f"{_relation(table, alias)}{pin}"


def _append(connection: object, relation: str, given: dict[object, Row]) -> int:
    # DuckLake lets two inserts into one table commit. A DELETE that matches no row makes this
    # transaction conflict with another landing, so the later one reads what the other stored.
    execute(connection, f"DELETE FROM {relation} WHERE false")  # noqa: S608
    stored = {
        row["claim_id"]: row
        for row in read_records(
            connection,
            _CLAIM_COLUMNS,
            f"FROM {relation} WHERE claim_id IN (SELECT unnest(?::VARCHAR[]))",
            (list(given),),
        )
    }
    for claim_id, row in stored.items():
        _require_same(given[claim_id], row)
    fresh = [row for claim_id, row in given.items() if claim_id not in stored]
    if fresh:
        append_records(connection, relation, _CLAIM_COLUMNS, fresh)
    return len(fresh)


def _require_same(row: Row, first: Row) -> None:
    """Refuse a claim whose id is taken by one with other content."""
    changed = [name for name in row if name not in _ARRIVAL and row[name] != first[name]]
    if changed:
        raise LakeError(
            f"claim {row['claim_id']} is already given with another {changed[0]};"
            " a changed row is a new claim with a new id"
        )
