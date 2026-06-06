# Design: examples-public-entrypoint-contracts-20260606

## Boundary

This change does not alter example topology or workflow command selection. It tightens the public
entrypoint contract already implied by `repo-ontology-governance`: cataloged public examples must
declare whether they produce a deterministic payload, a process exit code, or spec-builder source.

## Decisions

- Keep `CORE_EXAMPLE_PATHS` and `PIPELINE_DSL_EXAMPLE_PATHS` as the public subject inventories, and
  derive their exit-code classification through `CORE_EXIT_CODE_EXAMPLE_PATHS` and
  `PIPELINE_DSL_EXIT_CODE_EXAMPLE_PATHS`.
- Keep data-platform's finer payload, exit-code, e2e, and spec-source categories intact.
- Add global public proof-kind constants so tests and docs can assert one classification across all
  public example subjects.
- Fix weak wrappers by changing their public `main()` annotations to `int`; do not change module
  names, command names, or private implementation package layout.

## Risk

The only behavior change is `examples/core/results/result_basics.py` now exits through
`raise SystemExit(main())` and its private runner returns `0`. That aligns it with the other local
smoke runners and makes workflow execution observe the same process contract as tests.
