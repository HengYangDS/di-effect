## ADDED Requirements

### Requirement: Orca Stream Graph Declares Its Keyed Public Output

An Orca stream graph MUST be declared from one source stream table, one time-series window engine
and one public output stream table, and MUST report `exactly_once` only when the public output
keys on the engine's time column and key column and `at_least_once` otherwise. The rendered
DolphinDB script MUST create the source, the engine and the output — a `keyedBuffer` naming the
keys or a plain `buffer` — and submit the graph.

#### Scenario: a keyed public output reports exactly-once and renders a keyed buffer

- GIVEN a tick stream table as the source and a public output keyed on the engine's time column `ts` and key column `symbol`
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
source column, a keyed output does not key on both the engine's time and key columns, a name is
not an identifier, two of the graph, source and output names coincide, a column type is not a
supported stream type, a column name repeats, the window or step is not a positive integer, the
metric text is empty or breaks its expression, or the source has no column.

#### Scenario: a time or key column outside the source is refused

- GIVEN an engine time column or key column that the source does not have
- WHEN the graph is declared
- THEN it MUST raise `ValueError` naming the column
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_key_or_time_column_outside_the_source_is_refused

#### Scenario: a keyed output must key on the engine's time and key columns

- GIVEN a keyed output whose keys omit one of the engine's time or key columns, add another column, or name a column outside them
- WHEN the graph is declared
- THEN it MUST raise `ValueError` naming the engine's time and key columns
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_keyed_output_must_key_on_the_engine_time_and_key_columns

#### Scenario: a duplicate column, an unsupported type or an empty source is refused

- GIVEN a source with a repeated column name, a column of a type outside the supported stream types, or no columns
- WHEN the graph is declared
- THEN it MUST raise `ValueError` naming the offending value
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_duplicate_column_an_unknown_type_or_an_empty_source_is_refused

#### Scenario: a name that is not an identifier is refused

- GIVEN a graph, source, output, column, engine time column or engine key column, or output key name that is not an identifier
- WHEN the graph is declared
- THEN it MUST raise `ValueError` naming the offending name
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_non_identifier_name_is_refused

#### Scenario: colliding graph, source and output names are refused

- GIVEN a graph name or output name equal to the source name or to the graph name
- WHEN the graph is declared
- THEN it MUST raise `ValueError` naming the three names
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_colliding_graph_source_and_output_names_are_refused

#### Scenario: a string of key columns is refused

- GIVEN one string where a sequence of key column names belongs, on an output or in deduplication
- WHEN the declaration is built or the rows are deduplicated
- THEN it MUST raise `TypeError` instead of treating the string as its characters
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_string_of_key_columns_is_refused

#### Scenario: a non-positive window or step or an empty metric is refused

- GIVEN a window or step that is not a positive integer, a boolean among them, or a metric text that is empty, multi-line or carries `]>`
- WHEN the graph is declared
- THEN it MUST raise `ValueError`
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_non_positive_window_or_step_or_an_empty_metric_is_refused

### Requirement: Repeated HA Stream Table Rows Deduplicate By Key

Rows delivered by an HA stream table write, which may repeat, MUST be deduplicated by their key
columns: one row per key survives, the last row seen for that key, in first-seen key order. An
empty key list, a repeated key column, a row missing a key column or an unhashable key value MUST
be refused with `ValueError`.

#### Scenario: a repeated key collapses to its last row

- GIVEN rows where a key appears more than once, between rows of other keys
- WHEN the rows are deduplicated by that key
- THEN one row per key MUST remain: the last row of each key, in the order its key first appeared
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_repeated_rows_collapse_to_the_last_row_of_each_key

#### Scenario: a key that cannot address a row is refused

- GIVEN an empty key list, a repeated key column, a row missing a key column or a key value that cannot be hashed
- WHEN the rows are deduplicated
- THEN it MUST raise `ValueError`
- Acceptance:
  tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py::test_a_deduplication_refuses_an_empty_repeated_or_missing_key
