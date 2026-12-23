"""Contract rows in lake tables: their columns, and one way to read and append them.

Responsibility: Turn rows whose times are the contract's UTC text into lake rows with instants, and
back into the same text.
Usage: Imported by the claims table and the verdict log.
Boundary: Private to the lakehouse package; no transaction, order or uniqueness rule.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from di_effect_data.cdc.events.normalize import Row
from di_effect_data.cdc.events.normalize import parse_ts
from di_effect_data.io.storage.lakehouse._duckdb import execute
from di_effect_data.io.storage.lakehouse._duckdb import fetch

# ============================================================================
# Types and Constants
# ============================================================================

INSTANT = "TIMESTAMP WITH TIME ZONE"
_FORMAT = "%Y-%m-%dT%H:%M:%S"

type Columns = Sequence[tuple[str, str]]

# ============================================================================
# Private Helpers
# ============================================================================


def declared(columns: Columns) -> str:
    """Return the column definitions of ``CREATE TABLE``."""
    return ", ".join(f"{name} {kind}" for name, kind in columns)


def instant_text(value: object) -> str:
    """Return a time in the one form that a lake table gives it back in."""
    return parse_ts(str(value)).strftime(_FORMAT)


def in_stored_form(row: Row, columns: Columns) -> Row:
    """Return a row's declared fields as a read of the table would return them."""
    return {
        name: instant_text(row[name]) if kind == INSTANT and row[name] is not None else row[name]
        for name, kind in columns
    }


def read_records(
    connection: object, columns: Columns, clauses: str, parameters: Sequence[object]
) -> list[Row]:
    """Return the rows that ``FROM ...`` clauses select, with their times as text."""
    # Going through the epoch gives UTC text whatever the connection's time zone is.
    selected = ", ".join(
        f"strftime(make_timestamp(epoch_us({name})), '{_FORMAT}')" if kind == INSTANT else name
        for name, kind in columns
    )
    names = [name for name, _ in columns]
    rows = fetch(connection, f"SELECT {selected} {clauses}", parameters)
    return [dict(zip(names, row, strict=True)) for row in rows]


def append_records(connection: object, table: str, columns: Columns, rows: Sequence[Row]) -> None:
    """Append rows as one statement, one list parameter for each column."""
    values = ", ".join(f"unnest(?::{kind}[])" for _, kind in columns)
    execute(
        connection,
        f"INSERT INTO {table} SELECT {values}",
        [
            [
                parse_ts(str(row[name])) if kind == INSTANT and row[name] is not None else row[name]
                for row in rows
            ]
            for name, kind in columns
        ],
    )
