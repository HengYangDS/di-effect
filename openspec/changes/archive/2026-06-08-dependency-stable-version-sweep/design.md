# Design: dependency-stable-version-sweep-20260606

## Decision

Use the repo's existing dependency authorities instead of introducing a new upgrade mechanism:

- Python direct dependency declarations remain in package `pyproject.toml` files and the root
  `tool.di_effect.*requirements` sections.
- Generated `.config/requirements/*.txt` files remain projections.
- Generated `.config/requirements/*.lock` files remain resolver outputs.
- Optional package catalog facts remain the source for provider dependency metadata used by
  registries and local stack checks.
- LikeC4 remains npm-managed under `tools/likec4`.

---

## Compatibility Ceilings

Two stable-version checks require explicit ceilings:

- `acryl-datahub==1.6.0` still requires `packaging<26`, so optional profile constraints keep
  `packaging>=25,<26`.
- `soda-core-pandas-dask==3.5.6` still routes through `dask-sql<2023.10`, so the data engineering
  profile keeps `dask[distributed]==2023.7.1`.

These are compatibility selections, not stale pins.

---

## Validation

The implementation is validated by generated requirements checks, resolver output, focused optional
catalog/provider tests, changed-file formatting and linting, command-literal checks, and OpenSpec
change validation.
