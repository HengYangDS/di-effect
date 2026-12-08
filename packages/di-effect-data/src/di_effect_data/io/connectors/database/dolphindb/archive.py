"""DolphinDB source of the archive lake.

Responsibility: List a DolphinDB table's closed partitions, compute a partition's digest on the
server under encoding v1, and fetch its rows with the declared schema.
Usage: Pass ``DolphinDbArchiveSource(session, database=…, table=…)`` to ``export_archive``; the
adapters' ``DolphinDbSession`` is a suitable session.
Boundary: No session lifecycle; no writes to the warehouse.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from datetime import date
from typing import TYPE_CHECKING
from typing import Protocol

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io.storage.archive.dataset import ArchiveColumn
from di_effect_data.io.storage.archive.dataset import ArchiveDataset
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.dataset import PartitionDigest
from di_effect_data.runtime.integrations.dependencies import data_runtime_optional_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_PYARROW

if TYPE_CHECKING:
    from di_effect_core.typing.dynamic import DynamicValue

# ============================================================================
# Types and Constants
# ============================================================================

_PYARROW = data_runtime_optional_dependency(DEPENDENCY_PYARROW)
_TABLE = 't = loadTable(params["database"], params["table"])\n'
_DAY = 'temporalParse(params["day"], "yyyy-MM-dd")'
# The DolphinDB types each kind may be read from. DolphinDB has no microsecond timestamp, and a
# type outside this table (FLOAT, CHAR, DATETIME, …) has no measured encoding, so both are refused.
_KIND_TYPES: Mapping[str, frozenset[str]] = {
    "string": frozenset({"SYMBOL", "STRING"}),
    "integer": frozenset({"SHORT", "INT", "LONG"}),
    "double": frozenset({"DOUBLE"}),
    "date": frozenset({"DATE"}),
}
_TIMESTAMP_TYPES: Mapping[str, frozenset[str]] = {
    "ms": frozenset({"TIMESTAMP"}),
    "ns": frozenset({"NANOTIMESTAMP"}),
}


class DolphinDbInlineClient(Protocol):
    """What the source needs from a DolphinDB session."""

    def run_inline(self, script: str, params: Mapping[str, object] | None = None) -> object:
        """Run script text with ``params`` defined for the run, and return its result."""
        ...


# ============================================================================
# Public API
# ============================================================================


class DolphinDbArchiveSource:
    """A DolphinDB DFS table as a source of the archive lake."""

    def __init__(self, client: DolphinDbInlineClient, *, database: str, table: str) -> None:
        """Bind the source to one table; ``database`` is its ``dfs://`` path."""
        self._client = client
        self._params = {
            "database": normalize_non_empty_str(database, field="database"),
            "table": normalize_non_empty_str(table, field="table"),
        }
        self._checked: set[ArchiveDataset] = set()

    def describe(self) -> Mapping[str, str]:
        """Return the engine and the server's version."""
        version = str(self._client.run_inline("version()")).split()
        return {"engine": "dolphindb", "version": version[0] if version else ""}

    def partitions(self, dataset: ArchiveDataset, through: date) -> tuple[date, ...]:
        """Return the days the table holds rows for, up to and including ``through``."""
        self._check(dataset)
        column = dataset.partition_column
        script = (
            f'{_TABLE}exec distinct temporalFormat({column}, "yyyy-MM-dd") from t'
            f' where {column} <= temporalParse(params["through"], "yyyy-MM-dd")'
        )
        result: DynamicValue = self._run(script, through=through.isoformat())
        return tuple(sorted(date.fromisoformat(str(value)) for value in result))

    def digest(self, dataset: ArchiveDataset, day: date) -> PartitionDigest:
        """Compute one day's digest on the server, refusing a day whose order is not a key.

        Raises:
            ArchiveError: Two rows share an order key, or an order column holds a null.
        """
        self._check(dataset)
        column = dataset.partition_column
        order = ", ".join(dataset.order)
        nulls = " or ".join(f"isNull({name})" for name in dataset.order)
        row = ' + "|" + '.join(dolphindb_value_script(item, item.name) for item in dataset.columns)
        watermark = dolphindb_value_script(
            dataset.column(dataset.watermark), f"max({dataset.watermark})"
        )
        # Identifiers come from a validated declaration; values travel in `params`.
        script = (
            f"{_TABLE}d = {_DAY}\n"  # noqa: S608
            f"m = select {row} as c from t where {column} = d order by {order}\n"
            f"keys = exec count(*) from (select count(*) from t where {column} = d"
            f" group by {order})\n"
            f"nulls = exec sum({nulls}) from t where {column} = d\n"
            f"wm = exec {watermark} from t where {column} = d\n"
            'hashed = ""\n'
            'if (size(m) > 0) { hashed = md5(concat(m.c, "\\n")) }\n'
            "dict(`rows`keys`nulls`watermark`checksum,"
            " [string(size(m)), string(keys), string(nulls), wm, hashed])"
        )
        result: DynamicValue = self._run(script, day=day.isoformat())
        rows, keys, null_count = (int(result[name] or 0) for name in ("rows", "keys", "nulls"))
        label = f"{dataset.name} {day.isoformat()}"
        if null_count:
            raise ArchiveError(
                f"{label}: {null_count} rows hold a null in the order {dataset.order}"
            )
        if keys != rows:
            raise ArchiveError(
                f"{label}: the order {dataset.order} is not a key ({rows} rows, {keys} keys)"
            )
        return PartitionDigest(
            rows=rows,
            watermark=str(result["watermark"] or ""),
            checksum=str(result["checksum"] or ""),
        )

    def fetch(self, dataset: ArchiveDataset, day: date) -> object:
        """Return one day's rows as an Arrow table with the declared schema.

        Raises:
            ArchiveError: The rows do not convert to the declared schema without loss.
        """
        self._check(dataset)
        columns = ", ".join(item.name for item in dataset.columns)
        script = f"{_TABLE}select {columns} from t where {dataset.partition_column} = {_DAY}"  # noqa: S608
        frame = self._run(script, day=day.isoformat())
        pyarrow = _PYARROW.require("di_effect_data.io.connectors.database.dolphindb.archive")
        try:
            table = pyarrow.Table.from_pandas(
                frame, schema=dataset.arrow_schema(), preserve_index=False
            )
        except (pyarrow.ArrowInvalid, pyarrow.ArrowTypeError) as exc:
            raise ArchiveError(
                f"{dataset.name} {day.isoformat()}: the rows do not fit the declared schema: {exc}"
            ) from None
        return table.replace_schema_metadata(None)

    def _check(self, dataset: ArchiveDataset) -> None:
        """Refuse a declaration that does not match the table's column types, once per dataset."""
        if dataset in self._checked:
            return
        types: DynamicValue = self._run(
            f"{_TABLE}d = schema(t).colDefs\ndict(d.name, d.typeString)"
        )
        found = {str(name): str(kind) for name, kind in dict(types).items()}
        problems = []
        if found.get(dataset.partition_column) != "DATE":
            problems.append(f"{dataset.partition_column} is {found.get(dataset.partition_column)}")
        for column in dataset.columns:
            allowed = _allowed_types(column)
            if found.get(column.name) not in allowed:
                problems.append(
                    f"{column.name} is {found.get(column.name)}, not one of {sorted(allowed)}"
                )
        if problems:
            raise ArchiveError(
                f"{dataset.name} does not match {self._params['table']}: {'; '.join(problems)}"
            )
        self._checked.add(dataset)

    def _run(self, script: str, **params: str) -> object:
        """Run one script with the table's location and ``params``."""
        return self._client.run_inline(script, {**self._params, **params})


def dolphindb_value_script(column: ArchiveColumn, expression: str) -> str:
    """Return DolphinDB script that encodes ``expression``, a value of ``column``'s kind."""
    if column.kind == "string":
        value = f"string({expression})"
        return f'string(strlen({value})) + ":" + {value}'
    if column.kind == "double":
        return f"string(long(round({expression} * {10 ** (column.scale or 0)})))"
    if column.kind == "timestamp":
        return f"string(long({expression}))"
    if column.kind == "date":
        return f"string(int({expression}))"
    return f"string({expression})"


# ============================================================================
# Private Helpers
# ============================================================================


def _allowed_types(column: ArchiveColumn) -> frozenset[str]:
    """Return the DolphinDB types a column may be read from."""
    if column.kind == "timestamp":
        return _TIMESTAMP_TYPES.get(column.unit or "", frozenset())
    return _KIND_TYPES[column.kind]
