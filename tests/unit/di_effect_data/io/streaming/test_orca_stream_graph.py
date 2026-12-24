"""Tests for the Orca stream graph declaration, script text and key deduplication."""

# ============================================================================
# Imports
# ============================================================================

import pytest
from attrs import evolve

from di_effect_data.io.streaming.orca import AT_LEAST_ONCE
from di_effect_data.io.streaming.orca import EXACTLY_ONCE
from di_effect_data.io.streaming.orca import OrcaStreamGraph
from di_effect_data.io.streaming.orca import StreamColumn
from di_effect_data.io.streaming.orca import StreamOutput
from di_effect_data.io.streaming.orca import WindowEngine
from di_effect_data.io.streaming.orca import deduplicate_by_key
from di_effect_data.io.streaming.orca import render_orca_graph

# ============================================================================
# Test Data
# ============================================================================

TICK_COLUMNS = (
    StreamColumn("ts", "DATETIME"),
    StreamColumn("symbol", "SYMBOL"),
    StreamColumn("price", "DOUBLE"),
    StreamColumn("volume", "LONG"),
)
OHLCV = "first(price) as open, max(price) as high, min(price) as low, last(price) as close"
ENGINE = WindowEngine(
    window=60,
    step=60,
    metrics=f"{OHLCV}, sum(volume) as volume",
    time_column="ts",
    key_column="symbol",
)
KEYED = StreamOutput("bars", ("symbol", "ts"))
UNKEYED = StreamOutput("bars")

# ============================================================================
# Private Helpers
# ============================================================================


def _graph(*, output: StreamOutput = KEYED) -> OrcaStreamGraph:
    return OrcaStreamGraph(
        name="intraday_bars",
        source="ticks",
        columns=TICK_COLUMNS,
        engine=ENGINE,
        output=output,
    )


# ============================================================================
# Tests
# ============================================================================


def test_a_keyed_output_reports_exactly_once_and_renders_a_keyed_buffer() -> None:
    graph = _graph()

    assert graph.consistency == EXACTLY_ONCE
    assert ' .keyedBuffer("bars", `symbol`ts)\n' in render_orca_graph(graph)


def test_the_rendered_script_creates_the_source_engine_and_output_and_submits() -> None:
    script = render_orca_graph(_graph())

    assert script == (
        'g = createStreamGraph("intraday_bars")\n'
        'g.source("ticks", `ts`symbol`price`volume, [DATETIME, SYMBOL, DOUBLE, LONG])\n'
        " .timeSeriesEngine(windowSize=60, step=60,"
        f" metrics=<[{ENGINE.metrics}]>, timeColumn=`ts, keyColumn=`symbol)\n"
        ' .keyedBuffer("bars", `symbol`ts)\n'
        "g.submit()\n"
    )


def test_an_unkeyed_output_reports_at_least_once_and_renders_a_plain_buffer() -> None:
    graph = _graph(output=UNKEYED)

    assert graph.consistency == AT_LEAST_ONCE
    assert ' .buffer("bars")\n' in render_orca_graph(graph)
    assert "keyedBuffer" not in render_orca_graph(graph)


def test_a_key_or_time_column_outside_the_source_is_refused() -> None:
    with pytest.raises(ValueError, match="'trade_time' is not a column of source 'ticks'"):
        evolve(_graph(), engine=evolve(ENGINE, time_column="trade_time"))
    with pytest.raises(ValueError, match="'venue' is not a column of source 'ticks'"):
        evolve(_graph(), engine=evolve(ENGINE, key_column="venue"))


def test_a_keyed_output_must_key_on_the_engine_time_and_key_columns() -> None:
    for keys in (("symbol",), ("ts",), ("symbol", "ts", "volume"), ("symbol", "date")):
        with pytest.raises(ValueError, match="must be the engine's time column 'ts' and key"):
            evolve(_graph(), output=StreamOutput("bars", keys))


def test_a_duplicate_column_an_unknown_type_or_an_empty_source_is_refused() -> None:
    with pytest.raises(ValueError, match=r"source columns repeat: \['price'\]"):
        evolve(_graph(), columns=(*TICK_COLUMNS, StreamColumn("price", "DOUBLE")))
    with pytest.raises(ValueError, match="has type 'DECIMAL128', not one of the supported"):
        StreamColumn("price", "DECIMAL128")
    with pytest.raises(ValueError, match="at least one column"):
        evolve(_graph(), columns=())


def test_a_non_identifier_name_is_refused() -> None:
    with pytest.raises(ValueError, match="graph must be an identifier, not 'intraday bars'"):
        evolve(_graph(), name="intraday bars")
    with pytest.raises(ValueError, match="source stream table must be an identifier, not 't-1'"):
        evolve(_graph(), source="t-1")
    with pytest.raises(ValueError, match="stream table must be an identifier, not '1bars'"):
        StreamOutput("1bars")
    with pytest.raises(ValueError, match="column must be an identifier, not 'trade time'"):
        StreamColumn("trade time", "DATETIME")
    with pytest.raises(ValueError, match="key column must be an identifier, not 'trade time'"):
        StreamOutput("bars", ("trade time", "ts"))
    with pytest.raises(ValueError, match="time column must be an identifier, not 'trade time'"):
        evolve(ENGINE, time_column="trade time")
    with pytest.raises(ValueError, match="key column must be an identifier, not 'trade time'"):
        evolve(ENGINE, key_column="trade time")


def test_colliding_graph_source_and_output_names_are_refused() -> None:
    with pytest.raises(ValueError, match=r"graph, source and output names must differ: \['ticks'"):
        evolve(_graph(), name="ticks")
    with pytest.raises(
        ValueError, match=r"graph, source and output names must differ: \['intraday_bars'"
    ):
        evolve(_graph(), output=StreamOutput("intraday_bars", ("symbol", "ts")))
    with pytest.raises(
        ValueError, match=r"graph, source and output names must differ: \['intraday_bars'"
    ):
        evolve(_graph(), output=StreamOutput("ticks"))


def test_a_string_of_key_columns_is_refused() -> None:
    with pytest.raises(TypeError, match="must be a sequence of column names, not 'ts'"):
        StreamOutput("bars", "ts")
    with pytest.raises(
        TypeError, match="key columns must be a sequence of column names, not a string"
    ):
        deduplicate_by_key([{"symbol": "A", "ts": 1}], "symbol")


def test_a_non_positive_window_or_step_or_an_empty_metric_is_refused() -> None:
    for field in ("window", "step"):
        for value in (0, -1, True, 1.5):
            with pytest.raises(ValueError, match=f"{field} must be a positive integer"):
                evolve(ENGINE, **{field: value})
    for metrics in ("", "   "):
        with pytest.raises(ValueError, match="metrics must be a non-empty expression"):
            evolve(ENGINE, metrics=metrics)
    for metrics in ("last(price) as close]>", "last(price) as close\n"):
        with pytest.raises(ValueError, match="must be one expression without"):
            evolve(ENGINE, metrics=metrics)


def test_repeated_rows_collapse_to_the_last_row_of_each_key() -> None:
    rows = [
        {"symbol": "B", "seq": 1},
        {"symbol": "A", "seq": 1},
        {"symbol": "B", "seq": 2},
        {"symbol": "A", "seq": 2},
        {"symbol": "B", "seq": 3},
    ]

    assert deduplicate_by_key(rows, ["symbol"]) == (
        {"symbol": "B", "seq": 3},
        {"symbol": "A", "seq": 2},
    )
    assert deduplicate_by_key(rows, ["symbol", "seq"]) == tuple(rows)


def test_a_deduplication_refuses_an_empty_repeated_or_missing_key() -> None:
    rows = [{"symbol": "A", "seq": 1}]
    with pytest.raises(ValueError, match="at least one key column"):
        deduplicate_by_key(rows, [])
    with pytest.raises(ValueError, match=r"key columns repeat: \['symbol'\]"):
        deduplicate_by_key(rows, ["symbol", "symbol"])
    with pytest.raises(ValueError, match=r"row 0 lacks the key columns \['ts'\]"):
        deduplicate_by_key(rows, ["symbol", "ts"])
    with pytest.raises(ValueError, match="row 0 has an unhashable key value"):
        deduplicate_by_key([{"symbol": ["A"]}], ["symbol"])
