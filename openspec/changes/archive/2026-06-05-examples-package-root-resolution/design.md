# Design: examples-package-root-resolution-20260606

## Reuse Decision

Reuse the existing `examples` import namespace and the existing data-platform projection modules.
The full-policy failure was not caused by missing projection modules; it was caused by the top-level
examples root being a namespace-like directory that could be shadowed by a third-party `examples`
package in the Python environment.

## Implementation

- Add `examples/__init__.py` with only a declaration docstring, matching package-init boundary
  policy.
- Keep the existing `examples.data_platform.hot_path._projections`,
  `examples.data_platform.quant._daily_factor_pipeline._projections`, and
  `examples.data_platform._runtime._data_map_health` modules as the canonical implementation
  surfaces.
- Add focused import-resolution tests rather than duplicating projection builders in tooling.

## Risk

The new root package declaration changes import resolution for `examples` from ambient namespace
behavior to an explicit repository-owned package. That is intentional: repo tooling already treats
`examples` as first-party, and the declaration prevents external packages with the same top-level
name from becoming a second authority.
