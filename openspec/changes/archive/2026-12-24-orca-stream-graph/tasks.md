# Tasks

## 1. Orca stream graph declaration and script text

- [x] 1.1 Add `di_effect_data.io.streaming.orca` with `StreamColumn`, `WindowEngine`,
      `StreamOutput`, `OrcaStreamGraph`, `render_orca_graph` and `deduplicate_by_key`. Done when
      a keyed graph reports `exactly_once` and renders the measured script shape, an unkeyed graph
      reports `at_least_once` and renders `buffer`, and every refused declaration raises
      `ValueError`.
- [x] 1.2 Cover the declaration, rendering, every refusal and deduplication by unit tests. Done
      when `tests/unit/di_effect_data/io/streaming/test_orca_stream_graph.py` passes.

## 2. Specification delta

- [x] 2.1 Add the two `data-platform` requirements with their scenarios and acceptance lines.
      Done when `openspec validate orca-stream-graph --strict` passes and
      `tests/unit/repository/test_spec_acceptance.py` passes.

## 3. Documentation claims

- [x] 3.1 Update the quant blueprint's "What Exists Today" row and the overview capability row to
      name the graph declaration, its script renderer and key deduplication. Done when the
      data-platform claims tests pass.

## 4. Verification

- [x] 4.1 Run the streaming, repository and platform unit tests, the lint and import sessions and
      the repository format check. Done when every session passes.
- [x] 4.2 Have the whole Change reviewed independently. Done when each finding is answered in code
      or in the design.
