## ADDED Requirements

### Requirement: Orca Stream Graph Declares Its Keyed Public Output

An Orca stream graph MUST be declared from one source stream table, one time-series window engine
and one public output stream table, and MUST report `exactly_once` only when the public output
names key columns and `at_least_once` otherwise. The rendered DolphinDB script MUST create the
source, the engine and the output — a `keyedBuffer` naming the keys or a plain `buffer` — and
submit the graph.

#### Scenario: a keyed public output reports exactly-once and renders a keyed buffer

- GIVEN a tick stream table as the source and a public output whose key columns are `symbol` and `ts`
- WHEN the graph is declared and rendered
- THEN it MUST report `exactly_once` and its script MUST carry a `keyedBuffer` output naming `symbol` and `ts`
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_keyed_output_reports_exactly_once_and_renders_a_keyed_buffer,
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_the_rendered_script_creates_the_source_engine_and_output_and_submits

#### Scenario: an unkeyed public output reports at-least-once and renders a plain buffer

- GIVEN a public output with no key columns
- WHEN the graph is declared and rendered
- THEN it MUST report `at_least_once` and its script MUST carry a plain `buffer` output
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_an_unkeyed_output_reports_at_least_once_and_renders_a_plain_buffer

### Requirement: A Stream Graph That Cannot Be Addressed Is Refused

A stream graph declaration MUST be refused with `ValueError` when a time or key column is not a
source column, a column type is unknown, a column name repeats, a name is not an identifier, the
window or step is not a positive integer, the metric text is empty, or the source has no column.

#### Scenario: a time or key column outside the source is refused

- GIVEN an engine time column or key column or an output key column that the source does not have
- WHEN the graph is declared
- THEN it MUST raise `ValueError` naming the column
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_key_or_time_column_outside_the_source_is_refused

#### Scenario: a duplicate column, an unknown type or an empty source is refused

- GIVEN a source with a repeated column name, a column of an unknown type, or no columns
- WHEN the graph is declared
- THEN it MUST raise `ValueError` naming the offending value
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_duplicate_column_an_unknown_type_or_an_empty_source_is_refused

#### Scenario: a name that is not an identifier is refused

- GIVEN a graph, source, output or column name that is not an identifier
- WHEN the graph is declared
- THEN it MUST raise `ValueError` naming the offending name
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_non_identifier_name_is_refused

#### Scenario: a non-positive window or step or an empty metric is refused

- GIVEN a window or step that is not a positive integer, a boolean among them, or an empty metric text
- WHEN the graph is declared
- THEN it MUST raise `ValueError`
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_non_positive_window_or_step_or_an_empty_metric_is_refused

### Requirement: Repeated HA Stream Table Rows Deduplicate By Key

Rows delivered by an HA stream table write, which may repeat, MUST be deduplicated by their key
columns: one row per key survives, the last row seen for that key, in first-seen key order. An
empty key list, a repeated key column or a row missing a key column MUST be refused with
`ValueError`.

#### Scenario: a repeated key collapses to its last row

- GIVEN rows where a key appears more than once, between rows of other keys
- WHEN the rows are deduplicated by that key
- THEN one row per key MUST remain: the last row of each key, in the order its key first appeared
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_repeated_rows_collapse_to_the_last_row_of_each_key

#### Scenario: a key that cannot address a row is refused

- GIVEN an empty key list, a repeated key column or a row missing a key column
- WHEN the rows are deduplicated
- THEN it MUST raise `ValueError`
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_deduplication_refuses_an_empty_repeated_or_missing_key
