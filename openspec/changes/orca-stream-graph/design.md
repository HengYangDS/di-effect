# Design: Declare an Orca Stream Graph and Its Keyed Public Output

## Context

DR-0060 selects Orca as the intraday stream-graph runtime, with HA stream tables as the entry,
and states that Orca exactly-once holds only when every public stream table other than the source
is a keyed stream table and that HA stream table writes are at-least-once, deduplicated by key.
DR-0065 measured on loopback that a graph ending in a plain `buffer` replays duplicates after a
restart and a graph ending in a `keyedBuffer` stays exactly-once. The target contract
(`target_architecture.py`) declares these values, and `_stream_ingress_issues` validates them;
neither declares a graph nor renders one. The kit's stream helpers today are Kafka source reads,
stream contexts and the CDC micro-batch step; no module builds a stream graph.

The tool survey for this Change (`tool-survey`, 2026-12-24) found no installed Skill, library or
CLI that declares a DolphinDB Orca stream graph or validates the keyed-output rule; the graph
is DolphinDB's own server-side API, and the kit's part is the declaration and the script text.

## Goals / Non-Goals

### Goals

- Declare an Orca stream graph as data: source stream table with column types, a time-series
  window engine, a public output stream table with its key columns.
- Report the delivery consistency the public output entails and render the DolphinDB script.
- Deduplicate the repeated rows an HA stream table write can deliver, by key.
- Refuse a declaration that cannot be rendered or whose keys cannot be addressed.

### Non-Goals

- Opening a session or submitting the rendered script to DolphinDB; a service test of a live
  graph stays with the DolphinDB gate evidence.
- Checkpoint configuration, recovery and replay on the same code path.
- Engines other than the time-series window engine, or several engines in one graph.
- The target contract's own validation of the declared stream ingress, which stays where it is.

## Decisions

### 1. The output's key columns decide the consistency

`OrcaStreamGraph.consistency` is `exactly_once` when its public output names key columns and
`at_least_once` otherwise. The output renders as `keyedBuffer(name, `k1`k2)` or `buffer(name)`.
This repeats DR-0065's measured relation between the checkpoint mode and the output table, and
names the same two values DolphinDB's `checkpointMod` uses. The graph never claims `exactly_once`
for an unkeyed output.

### 2. The declaration is validated at construction

Naming and type rules are checked when the frozen `OrcaStreamGraph` is built, so a graph that
exists is renderable:

- The graph name, source name and output name are identifiers (a letter or underscore followed by
  letters, digits or underscores): the names are passed to DolphinDB and must address a table.
- The source has at least one column; column names are identifiers and unique; each type is one
  of the DolphinDB stream column types `STREAM_TYPES`.
- The engine's time column and key column are source columns, the window and step are positive
  integers, and the metric text is not empty after stripping.
- Every key column of the output is a source column, and no key repeats.

Each refusal raises `ValueError` naming the offending value. The names are rendered in backtick
lists (`symbol`ts`) without quoting; restricting them to identifiers is what keeps that safe.

### 3. One engine stage and one public output

A first slice declares one `timeSeriesEngine` stage between the source and one output buffer,
which is the graph DR-0065 measured (ticks into 60-second bars). Longer chains and several
outputs are an extension point: they would become a tuple of stages and outputs and keep the same
consistency rule over every public output. They are not built here because no measured graph
uses them yet.

### 4. The rendered script is the measured shape

`render_orca_graph` returns the script text of the shape DR-0065 ran: a `createStreamGraph` call,
`.source(name, `columns, [TYPES])`, `.timeSeriesEngine(windowSize=…, step=…, metrics=<[…]>,
timeColumn=`…, keyColumn=`…)`, `.keyedBuffer(…)`or`.buffer(…)`, and `g.submit()`. Rendering is
text only and does no I/O.

### 5. Deduplication keeps the last row of each key

`deduplicate_by_key(rows, keys)` walks the rows in order and keeps, for each key tuple, the last
row seen, in the position of the first row with that key. A repeated HA stream table write
delivers the same rows again; a later row for the same key is the current value of that key. Keys
are the named columns' values, compared as Python values. An empty key list, a repeated key name
or a row without a key column raises `ValueError`.

### Alternatives

- **A generic stage list that mirrors every Orca engine.** It would encode each engine's
  parameters before any graph the kit runs needs them; the measured gate used one engine, so the
  first slice declares that one and leaves the stage list as the extension point.
- **Deriving the output columns from the engine's metrics.** The metric text is an opaque
  DolphinDB expression; parsing it would tie the kit to its grammar. The output carries its
  name and keys only, and the key columns are checked against the source columns.

## Risks / Trade-offs

- **The rendered script is not executed by the kit's tests.** A DolphinDB version that changes the
  Orca builder API would leave the text stale until the next gate measurement runs; the drift is
  caught by re-running the gate script.
- **A keyed output deduplicates by key in memory.** DolphinDB documents that exactly-once on a
  keyed stream table holds deduplication per key in memory, not globally; a graph restarted with
  lost state can lose that guarantee, as DR-0065 records.
- **The identifier rule is stricter than DolphinDB's.** Names with non-ASCII characters or spaces
  are refused; no table the kit writes uses one.
