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

from di_effect_data.io.connectors.database.dolphindb.table import DAY_SCRIPT
from di_effect_data.io.connectors.database.dolphindb.table import KIND_TYPES
from di_effect_data.io.connectors.database.dolphindb.table import TABLE_SCRIPT
from di_effect_data.io.connectors.database.dolphindb.table import DolphinDbTableSource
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
# DolphinDB has no microsecond timestamp, and a type outside this table (FLOAT, CHAR, DATETIME,
# …) has no measured encoding, so both are refused.
_TIMESTAMP_TYPES: Mapping[str, frozenset[str]] = {
    "ms": frozenset({"TIMESTAMP"}),
    "ns": frozenset({"NANOTIMESTAMP"}),
}

# ============================================================================
# Public API
# ============================================================================


class DolphinDbArchiveSource(DolphinDbTableSource[ArchiveDataset]):
    """A DolphinDB DFS table as a source of the archive lake."""

    _error = ArchiveError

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
            f"{TABLE_SCRIPT}d = {DAY_SCRIPT}\n"  # noqa: S608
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
        frame = self._select_day(dataset, day)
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

    def _type_problems(self, dataset: ArchiveDataset, found: Mapping[str, str]) -> list[str]:
        """Refuse a partition column that is not a DATE or a column outside its accepted types."""
        problems: list[str] = []
        if found.get(dataset.partition_column) != "DATE":
            problems.append(f"{dataset.partition_column} is {found.get(dataset.partition_column)}")
        for column in dataset.columns:
            allowed = _allowed_types(column)
            if found.get(column.name) not in allowed:
                problems.append(
                    f"{column.name} is {found.get(column.name)}, not one of {sorted(allowed)}"
                )
        return problems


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
    return KIND_TYPES[column.kind]
