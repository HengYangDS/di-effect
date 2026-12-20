"""DolphinDB source and warm-back holder of the lakehouse export.

Responsibility: List a DolphinDB table's closed days, fetch them in the source's types after
checking the table's column types against the declaration, and warm a day back into a DolphinDB
table through the exchange-local naive timestamp and decimal-string conversions, keeping a ledger
of each partition's verified mark.
Usage: Pass ``DolphinDbLakeSource(session, database=…, table=…)`` to ``export_lake`` and
``DolphinDbWarmBackTarget(session, database=…, table=…)`` to ``warm_back``; the adapters'
``DolphinDbSession`` is a suitable session.
Boundary: No session lifecycle; no database provisioning beyond the target's own ledger table.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from datetime import date
from typing import Protocol
from typing import cast

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.typing.dynamic import DynamicValue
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
_TABLE = 't = loadTable(params["database"], params["table"])\n'
_LEDGER = 't = loadTable(params["database"], params["ledger"])\n'
_DAY = 'temporalParse(params["day"], "yyyy-MM-dd")'
# The DolphinDB types each kind may be read from. A microsecond timestamp has no DolphinDB type
# (TIMESTAMP is milliseconds and NANOTIMESTAMP nanoseconds), so it is refused rather than rounded.
_KIND_TYPES: Mapping[str, frozenset[str]] = {
    "string": frozenset({"SYMBOL", "STRING"}),
    "integer": frozenset({"SHORT", "INT", "LONG"}),
    "double": frozenset({"DOUBLE"}),
    "date": frozenset({"DATE"}),
    "boolean": frozenset({"BOOL"}),
}
_TIMESTAMP_TYPES: Mapping[str, frozenset[str]] = {"ms": frozenset({"TIMESTAMP"})}
_DECIMAL_TYPES = frozenset({"DECIMAL32", "DECIMAL64", "DECIMAL128"})
_LEDGER_DEFAULT = "lake_warmback_marks"


class DolphinDbInlineClient(Protocol):
    """What the source and the target need from a DolphinDB session."""

    def run_inline(
        self,
        script: str,
        params: Mapping[str, object] | None = None,
        *,
        data: object | None = None,
    ) -> object:
        """Run script text with ``params`` and ``data`` defined, and return its result."""
        ...


# ============================================================================
# Public API
# ============================================================================


class DolphinDbLakeSource:
    """A DolphinDB DFS table as a source of the lakehouse export."""

    def __init__(self, client: DolphinDbInlineClient, *, database: str, table: str) -> None:
        """Bind the source to one table; ``database`` is its ``dfs://`` path."""
        self._client = client
        self._params = {
            "database": normalize_non_empty_str(database, field="database"),
            "table": normalize_non_empty_str(table, field="table"),
        }
        self._checked: set[LakeDataset] = set()

    def describe(self) -> Mapping[str, str]:
        """Return the engine and the server's version."""
        version = str(self._client.run_inline("version()")).split()
        return {"engine": "dolphindb", "version": version[0] if version else ""}

    def partitions(self, dataset: LakeDataset, through: date) -> tuple[date, ...]:
        """Return the days the table holds rows for, up to and including ``through``."""
        self._check(dataset)
        column = dataset.partition_column
        script = (
            f'{_TABLE}exec distinct temporalFormat({column}, "yyyy-MM-dd") from t'
            f' where {column} <= temporalParse(params["through"], "yyyy-MM-dd")'
        )
        result: DynamicValue = self._run(script, through=through.isoformat())
        return tuple(sorted(date.fromisoformat(str(value)) for value in result))

    def fetch(self, dataset: LakeDataset, day: date) -> object:
        """Return one day's rows as the session does: naive timestamps and exact decimals."""
        self._check(dataset)
        columns = ", ".join(column.name for column in dataset.columns)
        script = f"{_TABLE}select {columns} from t where {dataset.partition_column} = {_DAY}"  # noqa: S608
        return self._run(script, day=day.isoformat())

    def _check(self, dataset: LakeDataset) -> None:
        """Refuse a declaration that does not match the table's column types, once per dataset."""
        if dataset in self._checked:
            return
        types: DynamicValue = self._run(
            f"{_TABLE}d = schema(t).colDefs\ndict(d.name, d.typeString)"
        )
        found = {str(name): str(kind) for name, kind in dict(types).items()}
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
        if problems:
            raise LakeError(
                f"{dataset.name} does not match {self._params['table']}: {'; '.join(problems)}"
            )
        self._checked.add(dataset)

    def _run(self, script: str, **params: str) -> object:
        """Run one script with the table's location and ``params``."""
        return self._client.run_inline(script, {**self._params, **params})


class DolphinDbWarmBackTarget:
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
        self._client = client
        self._params = {
            "database": normalize_non_empty_str(database, field="database"),
            "table": normalize_non_empty_str(table, field="table"),
            "ledger": normalize_non_empty_str(ledger, field="ledger"),
        }
        self._ledger_ready = False

    def loaded(self, dataset: LakeDataset, day: date) -> tuple[str, str] | None:
        """Return the mark and fingerprint of the day's highest ledger revision, or ``None``."""
        self._ensure_ledger()
        script = (
            f"{_LEDGER}"  # noqa: S608
            f"d = {_DAY}\n"
            "m = select revision, high_water_mark, fingerprint from t"
            ' where dataset = params["dataset"] and day = d\n'
            'res = "0"\n'
            "if (size(m) > 0) {"
            ' res = "1:" + string(m.fingerprint[imax(m.revision)])'
            ' + ":" + string(m.high_water_mark[imax(m.revision)]) }\n'
            "res"
        )
        result = self._run(script, dataset=dataset.name, day=day.isoformat())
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
            f"{_TABLE}"  # noqa: S608
            f"d = {_DAY}\n"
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
        result: DynamicValue = self._run(f"{_TABLE}exec name from schema(t).colDefs")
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
            f"d = {_DAY}\n"
            "r = exec max(revision) from t"
            ' where dataset = params["dataset"] and day = d\n'
            "n = iif(isNull(r), 1l, long(r) + 1)\n"
            't.append!(table(params["dataset"] as dataset, d as day, n as revision,'
            ' params["high_water_mark"] as high_water_mark,'
            ' params["fingerprint"] as fingerprint))'
        )
        self._run(
            script,
            dataset=dataset.name,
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

    def _run(self, script: str, **params: str) -> object:
        """Run one script with the table's location and ``params``."""
        return self._client.run_inline(script, {**self._params, **params})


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
    return _KIND_TYPES[column.kind]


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
