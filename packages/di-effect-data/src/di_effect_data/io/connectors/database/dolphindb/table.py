"""Shared scaffolding of the DolphinDB table connectors.

Responsibility: Bind a DolphinDB DFS table to a session — validated location parameters, the
``loadTable`` script prefix, ``describe()``, the column-type lookup, the checked-declaration set
and the select-one-day script — and hold the template that checks a declaration against the
table's column types.
Usage: ``DolphinDbArchiveSource``, ``DolphinDbLakeSource`` and ``DolphinDbWarmBackTarget`` extend
the bases here and supply their own type rules and error.
Boundary: No session lifecycle; no row conversion.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from datetime import date
from typing import Protocol

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.typing.dynamic import DynamicValue

# ============================================================================
# Types and Constants
# ============================================================================

TABLE_SCRIPT = 't = loadTable(params["database"], params["table"])\n'
DAY_SCRIPT = 'temporalParse(params["day"], "yyyy-MM-dd")'
# The DolphinDB types each kind may be read from. A connector adds the kinds it alone accepts.
KIND_TYPES: Mapping[str, frozenset[str]] = {
    "string": frozenset({"SYMBOL", "STRING"}),
    "integer": frozenset({"SHORT", "INT", "LONG"}),
    "double": frozenset({"DOUBLE"}),
    "date": frozenset({"DATE"}),
    "boolean": frozenset({"BOOL"}),
}


class DolphinDbInlineClient(Protocol):
    """What the connectors need from a DolphinDB session."""

    def run_inline(
        self,
        script: str,
        params: Mapping[str, object] | None = None,
        *,
        data: object | None = None,
    ) -> object:
        """Run script text with ``params`` and ``data`` defined, and return its result."""
        ...


class DeclaredColumn(Protocol):
    """What the scaffolding reads from a declared column."""

    @property
    def name(self) -> str:
        """The column's name in the table."""
        ...


class DeclaredDataset(Protocol):
    """What the scaffolding reads from a declared dataset."""

    @property
    def name(self) -> str:
        """The dataset's name."""
        ...

    @property
    def partition_column(self) -> str:
        """The date column the table partitions by."""
        ...

    @property
    def columns(self) -> Sequence[DeclaredColumn]:
        """The declared columns, in table order."""
        ...


# ============================================================================
# Public API
# ============================================================================


class DolphinDbTable:
    """A DolphinDB DFS table bound to a session, with its validated location params."""

    def __init__(
        self,
        client: DolphinDbInlineClient,
        *,
        database: str,
        table: str,
        extra: Mapping[str, str] | None = None,
    ) -> None:
        """Bind the table; ``database`` is its ``dfs://`` path, ``extra`` more named locations."""
        self._client = client
        self._params = {
            "database": normalize_non_empty_str(database, field="database"),
            "table": normalize_non_empty_str(table, field="table"),
        }
        for name, value in (extra or {}).items():
            self._params[name] = normalize_non_empty_str(value, field=name)
        self._checked: set[object] = set()

    def describe(self) -> Mapping[str, str]:
        """Return the engine and the server's version."""
        version = str(self._client.run_inline("version()")).split()
        return {"engine": "dolphindb", "version": version[0] if version else ""}

    def _run(self, script: str, **params: str) -> object:
        """Run one script with the table's location and ``params``."""
        return self._client.run_inline(script, {**self._params, **params})

    def _column_types(self) -> dict[str, str]:
        """Return the table's column types by name, as the server reports them."""
        types: DynamicValue = self._run(
            f"{TABLE_SCRIPT}d = schema(t).colDefs\ndict(d.name, d.typeString)"
        )
        return {str(name): str(kind) for name, kind in dict(types).items()}

    def _select_day(self, dataset: DeclaredDataset, day: date) -> object:
        """Return the rows of one day as the session sends them."""
        columns = ", ".join(column.name for column in dataset.columns)
        # Identifiers come from a validated declaration; values travel in `params`.
        script = (
            f"{TABLE_SCRIPT}select {columns} from t"  # noqa: S608
            f" where {dataset.partition_column} = {DAY_SCRIPT}"
        )
        return self._run(script, day=day.isoformat())


class DolphinDbTableSource[DatasetT: DeclaredDataset](DolphinDbTable):
    """A table bound as a source of a declared dataset, checked against the table's types."""

    _error: type[Exception]

    def partitions(self, dataset: DatasetT, through: date) -> tuple[date, ...]:
        """Return the days the table holds rows for, up to and including ``through``."""
        self._check(dataset)
        column = dataset.partition_column
        script = (
            f'{TABLE_SCRIPT}exec distinct temporalFormat({column}, "yyyy-MM-dd") from t'
            f' where {column} <= temporalParse(params["through"], "yyyy-MM-dd")'
        )
        result: DynamicValue = self._run(script, through=through.isoformat())
        return tuple(sorted(date.fromisoformat(str(value)) for value in result))

    def _check(self, dataset: DatasetT) -> None:
        """Refuse a declaration that does not match the table's column types, once per dataset."""
        if dataset in self._checked:
            return
        found = self._column_types()
        problems = self._type_problems(dataset, found)
        if problems:
            raise self._error(
                f"{dataset.name} does not match {self._params['table']}: {'; '.join(problems)}"
            )
        self._checked.add(dataset)

    def _type_problems(self, dataset: DatasetT, found: Mapping[str, str]) -> list[str]:
        """Return how the table's column types depart from the declaration."""
        raise NotImplementedError
