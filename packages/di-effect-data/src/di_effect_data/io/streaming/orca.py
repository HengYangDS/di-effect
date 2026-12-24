"""Orca stream graph declaration and script text.

Responsibility: Declare an intraday DolphinDB Orca stream graph as data, report the delivery
consistency its public output entails, render the DolphinDB script that submits the graph, and
deduplicate the repeated rows an HA stream table write can deliver.
Usage: Build ``OrcaStreamGraph`` from ``StreamColumn``, ``WindowEngine`` and ``StreamOutput``,
call ``render_orca_graph`` for the script text and read ``consistency`` for the guarantee; call
``deduplicate_by_key`` on rows read from an HA stream table.
Boundary: Renders text and deduplicates rows only; opens no session, submits no graph, configures
no checkpoint and runs nothing.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence

from attrs import field
from attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

STREAM_TYPES: frozenset[str] = frozenset(
    {
        "BOOL",
        "CHAR",
        "SHORT",
        "INT",
        "LONG",
        "FLOAT",
        "DOUBLE",
        "DATE",
        "TIME",
        "DATETIME",
        "TIMESTAMP",
        "SYMBOL",
        "STRING",
    }
)
EXACTLY_ONCE = "exactly_once"
AT_LEAST_ONCE = "at_least_once"
_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

# ============================================================================
# Public API
# ============================================================================


@frozen
class StreamColumn:
    """One column of a stream table: its name and its DolphinDB type.

    Raises:
        ValueError: The name is not an identifier, or the type is not in ``STREAM_TYPES``.
    """

    name: str
    kind: str

    def __attrs_post_init__(self) -> None:
        """Check the column name and type."""
        _require_identifier(self.name, "column")
        if self.kind not in STREAM_TYPES:
            raise ValueError(
                f"stream column {self.name!r} has unknown type {self.kind!r};"
                f" expected one of {sorted(STREAM_TYPES)}"
            )


@frozen
class WindowEngine:
    """A time-series window engine stage.

    Attributes:
        window: Window size in units of the time column.
        step: Step between window outputs, in units of the time column.
        metrics: The aggregate expression text inside ``<[...]>``, such as
            ``first(price) as open, sum(volume) as volume``.
        time_column: The source column holding the event time.
        key_column: The source column whose distinct values are kept apart.

    Raises:
        ValueError: A name is not an identifier, the window or step is not a positive integer, or
            the metric text is empty.
    """

    window: int
    step: int
    metrics: str
    time_column: str
    key_column: str

    def __attrs_post_init__(self) -> None:
        """Check the engine's columns, window and metric text."""
        _require_identifier(self.time_column, "time column")
        _require_identifier(self.key_column, "key column")
        for name in ("window", "step"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"window engine {name} must be a positive integer, not {value!r}")
        if not isinstance(self.metrics, str) or not self.metrics.strip():
            raise ValueError("window engine metrics must be a non-empty expression")
        object.__setattr__(self, "metrics", self.metrics.strip())


@frozen
class StreamOutput:
    """A public output stream table of the graph.

    Attributes:
        name: The stream table's name.
        keys: The key columns; empty for a plain, unkeyed buffer.

    Raises:
        ValueError: The name or a key column is not an identifier, or a key column repeats.
    """

    name: str
    keys: tuple[str, ...] = field(factory=tuple, converter=tuple)

    def __attrs_post_init__(self) -> None:
        """Check the output name and its key columns."""
        _require_identifier(self.name, "stream table")
        for key in self.keys:
            _require_identifier(key, "key column")
        _require_unique(self.keys, "output key columns")


@frozen
class OrcaStreamGraph:
    """One Orca stream graph: a source stream table, one window engine and one public output.

    Attributes:
        name: The graph's name.
        source: The source stream table's name.
        columns: The source's columns.
        engine: The time-series window engine between the source and the output.
        output: The public output stream table.

    Raises:
        ValueError: A name is not an identifier, the source has no column or repeats one, or a
            time, key or output key column is not a source column.
    """

    name: str
    source: str
    columns: tuple[StreamColumn, ...]
    engine: WindowEngine
    output: StreamOutput

    def __attrs_post_init__(self) -> None:
        """Check the names, the source columns and every column the graph refers to."""
        _require_identifier(self.name, "graph")
        _require_identifier(self.source, "source stream table")
        if not self.columns:
            raise ValueError("a stream graph source needs at least one column")
        names = [column.name for column in self.columns]
        _require_unique(names, "source columns")
        for column in (self.engine.time_column, self.engine.key_column, *self.output.keys):
            if column not in names:
                raise ValueError(f"column {column!r} is not a column of source {self.source!r}")

    @property
    def consistency(self) -> str:
        """Return ``exactly_once`` when the public output is keyed, else ``at_least_once``."""
        return EXACTLY_ONCE if self.output.keys else AT_LEAST_ONCE


def render_orca_graph(graph: OrcaStreamGraph) -> str:
    """Return the DolphinDB script text that creates and submits the graph."""
    columns = "`" + "`".join(column.name for column in graph.columns)
    kinds = ", ".join(column.kind for column in graph.columns)
    engine = graph.engine
    if graph.output.keys:
        keys = "`" + "`".join(graph.output.keys)
        output = f'keyedBuffer("{graph.output.name}", {keys})'
    else:
        output = f'buffer("{graph.output.name}")'
    return (
        f'g = createStreamGraph("{graph.name}")\n'
        f'g.source("{graph.source}", {columns}, [{kinds}])\n'
        f" .timeSeriesEngine(windowSize={engine.window}, step={engine.step},"
        f" metrics=<[{engine.metrics}]>, timeColumn=`{engine.time_column},"
        f" keyColumn=`{engine.key_column})\n"
        f" .{output}\n"
        "g.submit()\n"
    )


def deduplicate_by_key(
    rows: Iterable[Mapping[str, object]], keys: Sequence[str]
) -> tuple[Mapping[str, object], ...]:
    """Return one row per key: the last row seen for each key, in first-seen key order.

    Raises:
        ValueError: No key column is named, a key repeats or is not an identifier, or a row lacks
            a key column.
    """
    names = tuple(keys)
    if not names:
        raise ValueError("deduplication needs at least one key column")
    for key in names:
        _require_identifier(key, "key column")
    _require_unique(names, "key columns")
    kept: dict[tuple[object, ...], Mapping[str, object]] = {}
    for index, row in enumerate(rows):
        missing = [key for key in names if key not in row]
        if missing:
            raise ValueError(f"row {index} lacks the key columns {missing}")
        kept[tuple(row[key] for key in names)] = row
    return tuple(kept.values())


# ============================================================================
# Private Helpers
# ============================================================================


def _require_identifier(value: object, label: str) -> None:
    if not isinstance(value, str) or _IDENTIFIER.fullmatch(value) is None:
        raise ValueError(f"{label} must be an identifier, not {value!r}")


def _require_unique(names: Sequence[str], label: str) -> None:
    repeated = sorted({name for name in names if names.count(name) > 1})
    if repeated:
        raise ValueError(f"{label} repeat: {repeated}")
