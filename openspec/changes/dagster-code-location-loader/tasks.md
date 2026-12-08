# Tasks

## 1. The proof

- [x] 1.1 Add a test to `tests/integration/examples/test_dagster_code_location.py` that runs
      `dagster definitions validate` on the examples' Dagster module without an attribute and asserts
      that it succeeds. Verify: it fails on the current module with Dagster's refusal of more than
      one `Definitions` object.

## 2. The code location

- [x] 2.1 Build the projections of `examples/data_platform/stacks/dagster/repository.py` inside one
      private function and bind only `defs` at module scope. Verify: the test of 1.1 passes, and the
      stack test in `tests/unit/examples/test_stack_code_locations.py` passes unchanged.

## 3. Gates

- [x] 3.1 Run the repository's full proof through ETHOS on the final commit and verify every gate
      passes, the test of 1.1 among those the `behavior` gate runs.
- [x] 3.2 Run the official `openspec validate dagster-code-location-loader --strict` and verify it
      passes.
