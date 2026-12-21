"""ClickHouse warm-back holder of the lakehouse export.

Responsibility: Replace one trading day's rows of a ClickHouse table over the Arrow-through-DuckDB
bridge, read the day back, and keep the high-water mark ledger that makes warm-back idempotent.
Usage: Pass ``ClickHouseWarmBackTarget`` to ``warm_back``; its Arrow IPC stream is posted over HTTP
(DR-0062, DR-0063).
Boundary: No server provisioning or user management; ClickHouse holds no multi-table transaction,
so the verified mark in the ledger, not a transaction, makes a repeated warm-back safe.
"""

# ============================================================================
# Imports
# ============================================================================

import base64
import json
from datetime import date
from typing import cast
from urllib.parse import urlencode

from di_effect_adapters.network.http import HttpStatusError
from di_effect_adapters.network.http import send_http_request
from di_effect_core.typing.dynamic import DynamicValue
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.dataset import plain_identifier
from di_effect_data.runtime.integrations.dependencies import data_runtime_optional_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_PYARROW

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_LEDGER = "lake_warmback_marks"
_PYARROW = data_runtime_optional_dependency(DEPENDENCY_PYARROW)
_ARROW_STREAM = "application/vnd.apache.arrow.stream"
_LEDGER_COLUMNS = ("dataset", "day", "revision", "high_water_mark", "fingerprint")
_LEDGER_DDL = (
    "CREATE TABLE IF NOT EXISTS {ledger} (dataset String, day Date, revision UInt64,"
    " high_water_mark String, fingerprint String)"
    " ENGINE = ReplacingMergeTree(revision) ORDER BY (dataset, day)"
)


# ============================================================================
# Public API
# ============================================================================


class ClickHouseWarmBackTarget:
    """A ClickHouse table as warm-back holder, with its mark ledger created on first use."""

    def __init__(
        self,
        *,
        url: str,
        username: str,
        password: str,
        table: str,
        ledger: str = _DEFAULT_LEDGER,
        timeout: float | None = None,
    ) -> None:
        """Bind the holder to one table; ``url`` is the server's HTTP base, e.g. ``http://host:8123``."""
        if not isinstance(url, str) or not url.startswith(("http://", "https://")):
            raise ValueError(f"url must be an http or https base URL, not {url!r}")
        self._url = url.rstrip("/")
        token = base64.b64encode(f"{username}:{password}".encode()).decode("ascii")
        self._authorization = f"Basic {token}"
        self._table = plain_identifier(table, field="table")
        self._ledger = plain_identifier(ledger, field="ledger")
        self._timeout = timeout
        self._ledger_ready = False

    def loaded(self, dataset: LakeDataset, day: date) -> tuple[str, str] | None:
        """Return the high-water mark and fingerprint the ledger holds for the day, or ``None``."""
        self._ensure_ledger()
        body = self._post(
            f"SELECT high_water_mark, fingerprint FROM {self._ledger} FINAL"  # noqa: S608
            f" WHERE dataset = {_string(dataset.qualified)} AND day = {_date(day)}"
            " FORMAT JSONEachRow"
        )
        lines = [line for line in body.decode("utf-8").splitlines() if line.strip()]
        if not lines:
            return None
        row = json.loads(lines[0])
        return str(row["high_water_mark"]), str(row["fingerprint"])

    def load(self, dataset: LakeDataset, day: date, rows: object) -> object:
        """Serialize the relation, replace the day's rows with it, and read the day back.

        The stream is built before the delete, so a conversion failure leaves the day in place.
        """
        self._ensure_ledger()
        where = f" WHERE {_quote(dataset.partition_column)} = {_date(day)}"
        stream = _arrow_stream(cast("DynamicValue", rows).to_arrow_table())
        self._post(f"ALTER TABLE {self._table} DELETE{where} SETTINGS mutations_sync = 2")
        self._post(
            f"INSERT INTO {self._table} FORMAT ArrowStream",
            body=stream,
            content_type=_ARROW_STREAM,
        )
        columns = ", ".join(_quote(column.name) for column in dataset.columns)
        body = self._post(
            f"SELECT {columns} FROM {self._table}{where} FORMAT ArrowStream"  # noqa: S608
        )
        return _read_arrow(body)

    def record(
        self,
        dataset: LakeDataset,
        day: date,
        *,
        high_water_mark: str,
        fingerprint: str,
    ) -> None:
        """Append the day's verified mark as the next ledger revision."""
        self._ensure_ledger()
        columns = ", ".join(_LEDGER_COLUMNS)
        scope = f" WHERE dataset = {_string(dataset.qualified)} AND day = {_date(day)}"
        self._post(
            f"INSERT INTO {self._ledger} ({columns})"  # noqa: S608
            f" SELECT {_string(dataset.qualified)}, {_date(day)}, coalesce(max(revision), 0) + 1,"
            f" {_string(high_water_mark)}, {_string(fingerprint)}"
            f" FROM {self._ledger} FINAL{scope}"
        )

    def _ensure_ledger(self) -> None:
        """Create the ledger table when absent, once per target."""
        if self._ledger_ready:
            return
        self._post(_LEDGER_DDL.format(ledger=self._ledger))
        self._ledger_ready = True

    def _post(
        self,
        sql: str,
        *,
        body: bytes | None = None,
        content_type: str | None = None,
    ) -> bytes:
        """Post one SQL statement, turning an HTTP error status into a ``LakeError``."""
        headers: dict[str, str] = {"Authorization": self._authorization}
        if content_type is not None:
            headers["Content-Type"] = content_type
        url = f"{self._url}/?{urlencode({'query': sql})}"
        try:
            return send_http_request("POST", url, headers=headers, body=body, timeout=self._timeout)
        except HttpStatusError as exc:
            status = exc.status_code
            exc.close()
            raise LakeError(
                f"clickhouse refused a lakehouse request: http status {status}"
            ) from None


# ============================================================================
# Private Helpers
# ============================================================================


def _arrow_stream(table: object) -> bytes:
    """Serialize an Arrow table as an Arrow IPC stream."""
    pyarrow: DynamicValue = _PYARROW.require(
        "di_effect_data.io.connectors.database.clickhouse.lakehouse"
    )
    sink = pyarrow.BufferOutputStream()
    with pyarrow.ipc.new_stream(sink, cast("DynamicValue", table).schema) as writer:
        writer.write_table(table)
    return bytes(sink.getvalue().to_pybytes())


def _read_arrow(body: bytes) -> object:
    """Read an Arrow IPC stream response as one Arrow table."""
    pyarrow: DynamicValue = _PYARROW.require(
        "di_effect_data.io.connectors.database.clickhouse.lakehouse"
    )
    return pyarrow.ipc.open_stream(pyarrow.BufferReader(body)).read_all()


def _quote(name: str) -> str:
    """Return a validated identifier quoted for ClickHouse."""
    return f'"{name}"'


def _string(value: str) -> str:
    """Return a value as a quoted ClickHouse string literal."""
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _date(day: date) -> str:
    """Return a date as a ClickHouse date expression."""
    return f"toDate('{day.isoformat()}')"
