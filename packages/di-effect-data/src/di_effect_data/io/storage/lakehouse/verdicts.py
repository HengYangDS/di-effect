"""The lake's append-only log of published compare verdicts.

Responsibility: Publish a passing compare's verdicts with the evidence row they name, each after and
superseding its key's last one, and read the last verdicts at a knowledge cutoff.
Usage: Call ``ensure_verdict_log`` once; then, at one snapshot, read the claims and
``last_verdicts``, compare, and call ``publish_verdicts`` with the snapshot and every table an input
of the compare was read from.
Boundary: No compare, claims table or published value; no blocked compare or replay is stored.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import UTC
from datetime import datetime

from di_effect_data.cdc.events.normalize import Row
from di_effect_data.cdc.events.normalize import parse_ts
from di_effect_data.contract.compare import CompareResult
from di_effect_data.io.storage.ducklake import DuckLakeCommit
from di_effect_data.io.storage.ducklake import run_ducklake_transaction
from di_effect_data.io.storage.lakehouse._duckdb import execute
from di_effect_data.io.storage.lakehouse._duckdb import fetch
from di_effect_data.io.storage.lakehouse.checked_write import StaleCheckError
from di_effect_data.io.storage.lakehouse.checked_write import run_checked_write
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.dataset import plain_identifier

# ============================================================================
# Types and Constants
# ============================================================================

VERDICT_TABLE = "lake_verdicts"
EVIDENCE_TABLE = "lake_compare_evidence"

_INSTANT = "TIMESTAMP WITH TIME ZONE"
_VERDICT_COLUMNS: tuple[tuple[str, str], ...] = (
    ("verdict_id", "VARCHAR"),
    ("dataset", "VARCHAR"),
    ("contract_version", "VARCHAR"),
    ("pk", "VARCHAR"),
    ("winner", "VARCHAR"),
    ("rule_version", "VARCHAR"),
    ("input_digest", "VARCHAR"),
    ("evidence_ref", "VARCHAR"),
    ("known_from", _INSTANT),
    ("supersedes", "VARCHAR"),
    ("gate", "VARCHAR"),
)
_EVIDENCE_COLUMNS: tuple[tuple[str, str], ...] = (
    ("reference", "VARCHAR"),
    ("kind", "VARCHAR"),
    ("dataset", "VARCHAR"),
    ("known_from", _INSTANT),
    ("detail", "VARCHAR"),
)
_FORMAT = "%Y-%m-%dT%H:%M:%S"
# Going through the epoch gives UTC text whatever the connection's time zone is.
_VERDICT_SELECT = ", ".join(
    f"strftime(make_timestamp(epoch_us({name})), '{_FORMAT}')" if kind == _INSTANT else name
    for name, kind in _VERDICT_COLUMNS
)

# ============================================================================
# Public API
# ============================================================================


def ensure_verdict_log(connection: object, *, alias: str = "lake") -> None:
    """Create the verdict and evidence tables when absent.

    Call it before a check takes its snapshot: creating a table makes every open check stale.
    """
    alias = plain_identifier(alias, field="alias")

    def create(lake: object) -> None:
        for table, columns in (
            (VERDICT_TABLE, _VERDICT_COLUMNS),
            (EVIDENCE_TABLE, _EVIDENCE_COLUMNS),
        ):
            declared = ", ".join(f"{name} {kind}" for name, kind in columns)
            execute(lake, f"CREATE TABLE IF NOT EXISTS {alias}.{table} ({declared})")

    run_ducklake_transaction(connection, create, alias=alias)


def last_verdicts(
    connection: object,
    dataset: str,
    pks: Iterable[str],
    *,
    as_of: str,
    snapshot: int | None = None,
    alias: str = "lake",
) -> list[Row]:
    """Return each key's published verdict with the latest knowledge time up to a cutoff.

    A verdict published later for an earlier cutoff changes the answer, unless the key already had
    a later one. Pass ``snapshot`` to read what the log held then.

    Args:
        connection: An open DuckDB connection with the lake catalog attached.
        dataset: The dataset contract's id.
        pks: The keys to read; a key without a verdict at the cutoff is absent from the result.
        as_of: The knowledge cutoff, as ``compare_sources`` takes it.
        snapshot: The catalog snapshot to read at; the current one when omitted.
        alias: The name the lake catalog is attached under.

    Returns:
        Verdict rows in key order, which ``compare_sources`` accepts as ``previous_verdicts``.

    Raises:
        LakeError: The log does not exist, or did not at the snapshot.
    """
    alias = plain_identifier(alias, field="alias")
    pin = "" if snapshot is None else f" AT (VERSION => {int(snapshot)})"
    return _last(connection, f"{alias}.{VERDICT_TABLE}{pin}", dataset, pks, parse_ts(as_of))


def publish_verdicts(
    connection: object,
    result: CompareResult,
    *,
    tables: Sequence[str],
    snapshot: int,
    attempts: int = 10,
    alias: str = "lake",
) -> DuckLakeCommit[int]:
    """Append a passing compare's verdicts and their evidence row in one commit.

    The commit rests on the tables the compare read, as ``run_checked_write`` states. Each verdict
    must be later than its key's last published one, supersede exactly it, and not lie in the
    future: the log is append-only, and a key would refuse every cutoff before such a verdict.

    Args:
        connection: An open DuckDB connection with the lake catalog attached, in no transaction.
        result: The compare to publish, judged with ``last_verdicts`` as its previous verdicts.
        tables: The ``namespace.table`` names of every input read from the lake: the claims, and
            pending corrections, falsifications or coverage when the compare took them from there.
        snapshot: The catalog snapshot they were read at.
        attempts: The most transactions to try, at least one.
        alias: The name the lake catalog is attached under.

    Returns:
        How many verdicts were appended, and how many attempts the commit took. Zero means that
        they were already published, or that the compare judged no key; then nothing is stored.

    Raises:
        StaleCheckError: A compared table changed, or a key's last published verdict is not the one
            the compare judged against. Read and compare again.
        LakeError: The gate did not pass, the compare replays older rules, its cutoff is in the
            future, or a verdict is not later than its key's last one, also when that one was
            published meanwhile, or is stored with other content.
        DuckLakeError: Every attempt was refused, or a commit failed for another reason.
    """
    alias = plain_identifier(alias, field="alias")
    if result.gate != "pass":
        raise LakeError(f"a compare whose gate is {result.gate!r} publishes no verdict")
    (evidence,) = result.evidence
    detail = evidence["detail"]
    if not isinstance(detail, Mapping) or _text(detail["rules_as_of"]) != _text(
        evidence["known_from"]
    ):
        raise LakeError("a replay under older rules is not published")
    if parse_ts(str(evidence["known_from"])) > datetime.now(UTC):
        raise LakeError(f"the cutoff {evidence['known_from']} is in the future; give it in UTC")
    verdicts = [{**row, "known_from": _text(row["known_from"])} for row in result.verdicts]
    return run_checked_write(
        connection,
        lambda lake: _append(lake, verdicts, evidence, alias=alias),
        tables=tables,
        snapshot=snapshot,
        attempts=attempts,
        alias=alias,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _append(connection: object, verdicts: list[Row], evidence: Row, *, alias: str) -> int:
    """Check the verdicts against the log and append them; return how many were appended."""
    log = f"{alias}.{VERDICT_TABLE}"
    stored = {
        row["verdict_id"]: row
        for row in _read(
            connection,
            f"FROM {log} WHERE dataset = ? AND verdict_id IN (SELECT unnest(?::VARCHAR[]))",
            (evidence["dataset"], [row["verdict_id"] for row in verdicts]),
        )
    }
    if all(stored.get(row["verdict_id"]) == row for row in verdicts):
        return 0
    if stored:
        raise LakeError(f"{min(map(str, stored))} is already published with other content")
    pks = [str(row["pk"]) for row in verdicts]
    last = {row["pk"]: row for row in _last(connection, log, str(evidence["dataset"]), pks, None)}
    for row in verdicts:
        _require_next(row, last.get(row["pk"]))
    _insert(connection, log, _VERDICT_COLUMNS, verdicts)
    detail = json.dumps(evidence["detail"], sort_keys=True)
    _insert(
        connection,
        f"{alias}.{EVIDENCE_TABLE}",
        _EVIDENCE_COLUMNS,
        [{**evidence, "known_from": _text(evidence["known_from"]), "detail": detail}],
    )
    return len(verdicts)


def _require_next(verdict: Row, last: Row | None) -> None:
    """Refuse a verdict that does not follow its key's last published one."""
    if last is not None and str(last["known_from"]) >= str(verdict["known_from"]):
        raise LakeError(
            f"{verdict['pk']} already has a verdict known from {last['known_from']},"
            f" so one known from {verdict['known_from']} is not published"
        )
    published = None if last is None else last["verdict_id"]
    if verdict["supersedes"] != published:
        raise StaleCheckError(
            f"{verdict['pk']} was judged against the verdict {verdict['supersedes']!r},"
            f" but the last published one is {published!r}"
        )


def _last(
    connection: object, log: str, dataset: str, pks: Iterable[str], cutoff: datetime | None
) -> list[Row]:
    """Return each key's verdict with the latest knowledge time, up to a cutoff when given."""
    known = "" if cutoff is None else " AND known_from <= ?"
    parameters: tuple[object, ...] = (dataset, list(pks))
    return _read(
        connection,
        f"FROM {log} WHERE dataset = ? AND pk IN (SELECT unnest(?::VARCHAR[])){known}"
        " QUALIFY row_number() OVER (PARTITION BY pk ORDER BY known_from DESC) = 1 ORDER BY pk",
        parameters if cutoff is None else (*parameters, cutoff),
    )


def _read(connection: object, clauses: str, parameters: Sequence[object]) -> list[Row]:
    """Return verdict rows in the form the compare gives them."""
    names = [name for name, _ in _VERDICT_COLUMNS]
    rows = fetch(connection, f"SELECT {_VERDICT_SELECT} {clauses}", parameters)
    return [dict(zip(names, row, strict=True)) for row in rows]


def _insert(
    connection: object, table: str, columns: Sequence[tuple[str, str]], rows: Sequence[Row]
) -> None:
    """Append rows as one statement, one list parameter for each column."""
    values = ", ".join(f"unnest(?::{kind}[])" for _, kind in columns)
    execute(
        connection,
        f"INSERT INTO {table} SELECT {values}",
        [
            [parse_ts(str(row[name])) if kind == _INSTANT else row[name] for row in rows]
            for name, kind in columns
        ],
    )


def _text(value: object) -> str:
    """Return a knowledge time in the one form the log is read back in."""
    return parse_ts(str(value)).strftime(_FORMAT)
