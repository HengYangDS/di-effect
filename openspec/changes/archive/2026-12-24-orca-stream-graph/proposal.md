# Proposal: Declare an Orca Stream Graph and Its Keyed Public Output

## Why

DR-0060 makes Orca the intraday stream-graph runtime and states that Orca exactly-once holds
only when every public stream table other than the source is a keyed stream table, and that HA
stream table writes are at-least-once and rely on key-column deduplication. DR-0065 measured both
on loopback: a graph ending in a plain `buffer` replayed duplicates after a restart, while a graph
ending in a `keyedBuffer` keyed on `symbol`ts stayed exactly-once, and a non-keyed graph refused an
`exactly_once` checkpoint mode. The target contract states the rule, but the kit holds no way to
declare an Orca stream graph, to report which consistency its public output entails, or to render
the DolphinDB script that creates and submits it; every intraday job would repeat the rule by
hand.

## What Changes

- **A stream graph declaration and its script.** `OrcaStreamGraph` in
  `di_effect_data.io.streaming.orca` names a source stream table with its columns and DolphinDB
  types, one time-series window engine and one public output buffer; `render_orca_graph(graph)`
  returns the DolphinDB `createStreamGraph` script text that creates the source, the engine and
  the output and submits the graph.
- **The consistency follows from the public output.** An output with key columns reports
  `exactly_once` and renders a `keyedBuffer` naming them; an output without key columns reports
  `at_least_once` and renders a plain `buffer`. A key or time column that is not a source column,
  an unknown column type, a duplicate column name, a non-positive window or step, and an empty
  metric text are refused with `ValueError`.
- **Repeated HA stream table rows collapse by key.** `deduplicate_by_key(rows, keys)` keeps the
  last row of each key in first-seen key order, for the repeated rows an HA stream table write
  can deliver. An empty key list, a repeated key or a row missing a key column is refused.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: adds the Orca stream graph requirement with its scenarios.

## Impact

- `packages/di-effect-data/src/di_effect_data/io/streaming/orca.py`
- `tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py`
- `docs/guides/data-platform/quant-platform-blueprint.md`,
  `docs/guides/data-platform/data-platform-overview.md`

Out of scope: submitting a graph to a DolphinDB server, checkpoint configuration and recovery,
replay on the same code path, an HA cluster, and any engine other than the time-series window
engine.
