"""DolphinDB source and warm-back holder of the lakehouse export.

Responsibility: List a DolphinDB table's closed days, fetch them in the source's types after
checking the table's column types against the declaration, drop one day's rows and count them
again, and warm a day back into a DolphinDB table through the exchange-local naive timestamp and
decimal-string conversions, keeping a ledger of each partition's verified mark.
Usage: Pass ``DolphinDbLakeSource(session, database=…, table=…)`` to ``export_lake`` and
``retire_exported_partitions``, and ``DolphinDbWarmBackTarget(session, database=…, table=…)`` to
``warm_back``; the adapters' ``DolphinDbSession`` is a suitable session.
Boundary: No session lifecycle; no database provisioning beyond the target's own ledger table.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from datetime import date
from typing import cast

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.typing.dynamic import DynamicValue
from di_effect_data.io.connectors.database.dolphindb.table import DAY_SCRIPT
from di_effect_data.io.connectors.database.dolphindb.table import KIND_TYPES
from di_effect_data.io.connectors.database.dolphindb.table import TABLE_SCRIPT
from di_effect_data.io.connectors.database.dolphindb.table import DolphinDbInlineClient
from di_effect_data.io.connectors.database.dolphindb.table import DolphinDbTable
from di_effect_data.io.connectors.database.dolphindb.table import DolphinDbTableSource
from di_effect_data.io.storage.lakehouse.dataset import LakeColumn
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_data.io.storage.lakehouse.encoding import duckdb_converted_sql
from di_effect_data.runtime.integrations.dependencies import data_runtime_optional_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_DUCKDB

# ============================================================================
# Types and Constants
# ============================================================================

_DUCKDB = data_runtime_optional_dependency(DEPENDENCY_DUCKDB)
_LEDGER = 't = loadTable(params["database"], params["ledger"])\n'
# A microsecond timestamp has no DolphinDB type (TIMESTAMP is milliseconds and NANOTIMESTAMP
# nanoseconds), so it is refused rather than rounded.
_TIMESTAMP_TYPES: Mapping[str, frozenset[str]] = {"ms": frozenset({"TIMESTAMP"})}
_DECIMAL_TYPES = frozenset({"DECIMAL32", "DECIMAL64", "DECIMAL128"})
_LEDGER_DEFAULT = "lake_warmback_marks"


# ============================================================================
# Public API
# ============================================================================


class DolphinDbLakeSource(DolphinDbTableSource[LakeDataset]):
    """A DolphinDB DFS table as a source of the lakehouse export."""

    _error = LakeError

    def fetch(self, dataset: LakeDataset, day: date) -> object:
        """Return one day's rows as the session does: naive timestamps and exact decimals."""
        self._check(dataset)
        return self._select_day(dataset, day)

    def drop_day(self, dataset: LakeDataset, day: date) -> None:
        """Delete one day's rows and refuse a day that still holds rows after the delete."""
        self._check(dataset)
        partition = dataset.partition_column
        script = (
            f"{TABLE_SCRIPT}"
            f"d = {DAY_SCRIPT}\n"
            f"delete from t where {partition} = d\n"
            f"exec count(*) from t where {partition} = d"
        )
        remaining = int(_text(self._run(script, day=day.isoformat())))
        if remaining:
            label = f"{dataset.name} {day.isoformat()}"
            raise LakeError(f"{label}: {remaining} rows remain after the day's delete")

    def _type_problems(self, dataset: LakeDataset, found: Mapping[str, str]) -> list[str]:
        """Refuse columns outside their accepted types and decimals wider than declared."""
        problems: list[str] = []
        if _base_type(found.get(dataset.partition_column, "")) != "DATE":
            problems.append(f"{dataset.partition_column} is {found.get(dataset.partition_column)}")
        for column in dataset.columns:
            allowed = _allowed_types(column)
            if _base_type(found.get(column.name, "")) not in allowed:
                problems.append(
                    f"{column.name} is {found.get(column.name)}, not one of {sorted(allowed)}"
                )
        problems.extend(_scale_problems(dataset, found))
        return problems


class DolphinDbWarmBackTarget(DolphinDbTable):
    """A DolphinDB DFS table as warm-back holder, with its mark ledger in the same database."""

    def __init__(
        self,
        client: DolphinDbInlineClient,
        *,
        database: str,
        table: str,
        ledger: str = _LEDGER_DEFAULT,
    ) -> None:
        """Bind the holder to one table and its ledger; ``database`` is the ``dfs://`` path."""
        super().__init__(client, database=database, table=table)
        self._params["ledger"] = normalize_non_empty_str(ledger, field="ledger")
        self._ledger_ready = False

    def loaded(self, dataset: LakeDataset, day: date) -> tuple[str, str] | None:
        """Return the mark and fingerprint of the day's highest ledger revision, or ``None``."""
        self._ensure_ledger()
        script = (
            f"{_LEDGER}"  # noqa: S608
            f"d = {DAY_SCRIPT}\n"
            "m = select revision, high_water_mark, fingerprint from t"
            ' where dataset = params["dataset"] and day = d\n'
            'res = "0"\n'
            "if (size(m) > 0) {"
            ' res = "1:" + string(m.fingerprint[imax(m.revision)])'
            ' + ":" + string(m.high_water_mark[imax(m.revision)]) }\n'
            "res"
        )
        result = self._run(script, dataset=dataset.qualified, day=day.isoformat())
        text = _text(result)
        if not text.startswith("1:"):
            return None
        _, fingerprint, mark = text.split(":", 2)
        return mark, fingerprint

    def load(self, dataset: LakeDataset, day: date, rows: object) -> object:
        """Cast decimals from strings, replace the day's rows, and return the read-back rows.

        The script casts the uploaded rows before it deletes the day, so a cast failure leaves the
        holder's rows in place.
        """
        converted = duckdb_converted_sql(dataset, direction="to_warehouse")
        relation: DynamicValue = _dynamic(rows).query(
            "_lakehouse_rows",
            f"SELECT {converted} FROM _lakehouse_rows",  # noqa: S608
        )
        frame: DynamicValue = relation.fetchdf()
        names = ", ".join(column.name for column in dataset.columns)
        typed = ", ".join(_typed_column(column) for column in self._columns(dataset))
        partition = dataset.partition_column
        script = (
            f"{TABLE_SCRIPT}"  # noqa: S608
            f"d = {DAY_SCRIPT}\n"
            f"typed = select {typed} from data\n"
            f"delete from t where {partition} = d\n"
            "t.append!(typed)\n"
            f"select {names} from t where {partition} = d"
        )
        readback = self._client.run_inline(
            script, {**self._params, "day": day.isoformat()}, data=frame
        )
        return _lake_arrow(dataset, readback)

    def _columns(self, dataset: LakeDataset) -> tuple[LakeColumn, ...]:
        """Return the dataset's columns in the table's order, which ``append!`` matches."""
        result: DynamicValue = self._run(f"{TABLE_SCRIPT}exec name from schema(t).colDefs")
        order = tuple(str(name) for name in result)
        declared = {column.name for column in dataset.columns}
        if set(order) != declared:
            raise LakeError(
                f"{dataset.name} does not match {self._params['table']}:"
                f" the table has columns {list(order)}, the declaration {sorted(declared)}"
            )
        return tuple(dataset.column(name) for name in order)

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
        script = (
            f"{_LEDGER}"
            f"d = {DAY_SCRIPT}\n"
            "r = exec max(revision) from t"
            ' where dataset = params["dataset"] and day = d\n'
            "n = iif(isNull(r), 1l, long(r) + 1)\n"
            't.append!(table(params["dataset"] as dataset, d as day, n as revision,'
            ' params["high_water_mark"] as high_water_mark,'
            ' params["fingerprint"] as fingerprint))'
        )
        self._run(
            script,
            dataset=dataset.qualified,
            day=day.isoformat(),
            high_water_mark=high_water_mark,
            fingerprint=fingerprint,
        )

    def _ensure_ledger(self) -> None:
        """Create the ledger table as a dimension table of the database when absent."""
        if self._ledger_ready:
            return
        script = (
            'if (!existsTable(params["database"], params["ledger"])) {\n'
            '  database(params["database"]).createTable('
            "table(1:0, `dataset`day`revision`high_water_mark`fingerprint,"
            ' [STRING, DATE, LONG, STRING, STRING]), params["ledger"])\n'
            "}\n"
        )
        self._client.run_inline(script, self._params)
        self._ledger_ready = True


# ============================================================================
# Private Helpers
# ============================================================================


def _base_type(type_string: str) -> str:
    """Return a DolphinDB type name without its scale, as DECIMAL128 from DECIMAL128(4)."""
    return type_string.split("(", 1)[0]


def _decimal_scale(type_string: str) -> int | None:
    """Return the scale DolphinDB writes in a decimal type string, as 4 from DECIMAL128(4)."""
    base, _, rest = type_string.partition("(")
    scale = rest.removesuffix(")")
    if base in _DECIMAL_TYPES and rest.endswith(")") and scale.isdigit():
        return int(scale)
    return None


def _allowed_types(column: LakeColumn) -> frozenset[str]:
    """Return the DolphinDB types a column may be read from."""
    if column.kind == "timestamp":
        return _TIMESTAMP_TYPES.get(column.unit or "", frozenset())
    if column.kind == "decimal":
        return _DECIMAL_TYPES
    return KIND_TYPES[column.kind]


def _scale_problems(dataset: LakeDataset, types: Mapping[str, str]) -> list[str]:
    """Refuse a decimal column whose source scale is unreadable or exceeds the declared scale."""
    problems: list[str] = []
    for column in dataset.columns:
        type_string = types.get(column.name, "")
        if column.kind != "decimal" or _base_type(type_string) not in _DECIMAL_TYPES:
            continue
        declared = column.scale or 0
        scale = _decimal_scale(type_string)
        if scale is None:
            problems.append(f"{column.name} has no readable source scale in {type_string}")
        elif scale > declared:
            problems.append(
                f"{column.name} has source scale {scale}, more than the declared {declared}"
            )
    return problems


def _typed_column(column: LakeColumn) -> str:
    """Return the DolphinDB select item that converts one uploaded column to its holder type."""
    name = column.name
    if column.kind == "string":
        return f"string({name}) as {name}"
    if column.kind == "integer":
        return f"long({name}) as {name}"
    if column.kind == "double":
        return f"double({name}) as {name}"
    if column.kind == "decimal":
        return f"decimal128(string({name}), {column.scale}) as {name}"
    if column.kind == "timestamp":
        return f"timestamp({name}) as {name}"
    if column.kind == "date":
        return f"date({name}) as {name}"
    return f"bool({name}) as {name}"


def _lake_arrow(dataset: LakeDataset, frame: object) -> object:
    """Convert the read-back frame into the lake's Arrow types, with UTC instants."""
    duckdb: DynamicValue = _DUCKDB.require(
        "di_effect_data.io.connectors.database.dolphindb.lakehouse"
    )
    connection: DynamicValue = _dynamic(duckdb).connect()
    try:
        connection.register("_lakehouse_readback", frame)
        converted = duckdb_converted_sql(dataset, direction="to_lake")
        statement = f"SELECT {converted} FROM _lakehouse_readback"  # noqa: S608
        return connection.sql(statement).to_arrow_table()
    finally:
        connection.close()


def _dynamic(value: object) -> DynamicValue:
    """Return a value as a dynamically dispatched object."""
    return cast("DynamicValue", value)


def _text(value: object) -> str:
    """Return a DolphinDB string scalar as Python text."""
    if isinstance(value, bytes):
        return value.decode("utf-8")
    return str(value)
