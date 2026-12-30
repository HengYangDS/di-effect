"""Append-only SQLite store of the closed audit record.

Responsibility: keep every ``AuditEvent`` as one row of a SQLite database and find rows by the
closed record's filters.
Usage: construct ``AuditStore(path)`` and pass it as the ``audit`` sink of the read gateway or the
controlled writer; query it with ``find``.
Boundary: stores and queries the closed record only; no external audit owner, no retention rule,
no signing and no raw row values.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import sqlite3
from collections.abc import Sequence
from contextlib import closing
from pathlib import Path
from typing import Any

from attrs import fields

from di_effect_governance.policy.audit import AuditEvent
from di_effect_governance.policy.audit import PinRef

# ============================================================================
# Types and Constants
# ============================================================================

__all__ = ("AuditStore",)

_FIELDS = tuple(item.name for item in fields(AuditEvent))
_INTEGER_FIELDS = frozenset({"output_snapshot"})


def _column_type(name: str) -> str:
    """Return the SQL column type of one closed-record field."""
    if name == "event_id":
        return "TEXT NOT NULL UNIQUE"
    if name in _INTEGER_FIELDS:
        return "INTEGER"
    return "TEXT"


_COLUMNS = ", ".join(f'"{name}"' for name in _FIELDS)
_PLACEHOLDERS = ", ".join("?" for _ in _FIELDS)
_CREATE_TABLE = (
    'CREATE TABLE IF NOT EXISTS audit_events ("seq" INTEGER PRIMARY KEY AUTOINCREMENT, '
    + ", ".join(f'"{name}" {_column_type(name)}' for name in _FIELDS)
    + ")"
)
_CREATE_TRIGGERS = (
    (
        "CREATE TRIGGER IF NOT EXISTS audit_events_no_replace BEFORE INSERT ON audit_events "
        "WHEN EXISTS (SELECT 1 FROM audit_events WHERE event_id = NEW.event_id) "
        "BEGIN SELECT RAISE(ABORT, 'the audit store is append-only'); END"
    ),
    (
        "CREATE TRIGGER IF NOT EXISTS audit_events_no_update BEFORE UPDATE ON audit_events "
        "BEGIN SELECT RAISE(ABORT, 'the audit store is append-only'); END"
    ),
    (
        "CREATE TRIGGER IF NOT EXISTS audit_events_no_delete BEFORE DELETE ON audit_events "
        "BEGIN SELECT RAISE(ABORT, 'the audit store is append-only'); END"
    ),
)

# ============================================================================
# Public API
# ============================================================================


class AuditStore:
    """Append-only SQLite audit store: one row per closed ``AuditEvent``.

    A ``seq`` autoincrement column keeps insertion order. Triggers refuse an update, a delete
    and an insert whose ``event_id`` is already stored, so a stored record cannot be replaced.
    A failed write raises ``OSError`` so the caller refuses the audited action. Each call opens
    its own connection with ``synchronous=FULL``.
    """

    def __init__(self, path: Path | str) -> None:
        """Create the database, its table and triggers when missing."""
        self._path = Path(path)
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute("PRAGMA journal_mode=WAL")
                connection.execute(_CREATE_TABLE)
                for trigger in _CREATE_TRIGGERS:
                    connection.execute(trigger)
        except sqlite3.Error as exc:
            raise OSError(str(exc)) from exc

    def record(self, event: AuditEvent) -> None:
        """Insert one record, or raise ``OSError`` when the database cannot keep it."""
        values = tuple(self._value(name, getattr(event, name)) for name in _FIELDS)
        try:
            with closing(self._connect()) as connection, connection:
                connection.execute(
                    f"INSERT INTO audit_events ({_COLUMNS}) VALUES ({_PLACEHOLDERS})",  # noqa: S608
                    values,
                )
        except sqlite3.Error as exc:
            raise OSError(str(exc)) from exc

    def find(
        self,
        *,
        subject: str | None = None,
        team: str | None = None,
        actor: str | None = None,
        purpose: str | None = None,
        policy_version: str | None = None,
        read_mode: str | None = None,
        pins: Sequence[PinRef] | None = None,
    ) -> tuple[AuditEvent, ...]:
        """Return the records matching every given filter, oldest first."""
        clauses: list[str] = []
        parameters: list[object] = []
        for name, value in (
            ("subject", subject),
            ("team", team),
            ("actor", actor),
            ("purpose", purpose),
            ("policy_version", policy_version),
            ("read_mode", read_mode),
        ):
            if value is not None and value.strip():
                clauses.append(f'"{name}" = ?')
                parameters.append(value.strip())
        if pins is not None:
            wanted = sorted(pins, key=lambda pin: (pin.catalog, pin.snapshot_id))
            clauses.append('"input_pins" = ?')
            parameters.append(json.dumps([pin.to_payload() for pin in wanted], sort_keys=True))
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        try:
            with closing(self._connect()) as connection:
                rows = connection.execute(
                    f'SELECT {_COLUMNS} FROM audit_events{where} ORDER BY "seq"',  # noqa: S608
                    parameters,
                ).fetchall()
        except sqlite3.Error as exc:
            raise OSError(str(exc)) from exc
        return tuple(self._event(row) for row in rows)

    # ========================================================================
    # Private Helpers
    # ========================================================================

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path, timeout=5.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA synchronous=FULL")
        connection.execute("PRAGMA busy_timeout=5000")
        return connection

    @staticmethod
    def _value(name: str, value: object) -> object:
        if name == "input_pins":
            pins = value if isinstance(value, tuple) else ()
            return json.dumps([pin.to_payload() for pin in pins], sort_keys=True)
        if name == "obligations":
            items = value if isinstance(value, tuple) else ()
            return json.dumps(list(items))
        return value

    @staticmethod
    def _event(row: sqlite3.Row) -> AuditEvent:
        values: dict[str, Any] = {}
        for name in _FIELDS:
            raw = row[name]
            if name == "input_pins":
                values[name] = tuple(PinRef(**item) for item in json.loads(raw))
            elif name == "obligations":
                values[name] = tuple(json.loads(raw))
            else:
                values[name] = raw
        return AuditEvent(**values)
