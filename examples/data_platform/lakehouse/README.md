# Lakehouse Example

`lakehouse/` declares the curated bars table of the lake and the one daily pipeline that exports it:
closed DolphinDB days are pulled into `curated.bars` through `export_lake`, one transaction per
day, with the export manifest recording each partition's stamp. The module is a spec source: it
exposes `build_lake_export_spec()`, the job's settings and its work, and does not define `main()`.
The lakehouse contract lives in `di_effect_data.io.storage.lakehouse`; the
[DuckLake research zone guide](../../../docs/guides/data-platform/ducklake-research-zone.md)
describes the namespaces and the writers.

## Public Example

| File                         | Current role                                                     |
| ---------------------------- | ---------------------------------------------------------------- |
| [`pipeline.py`](pipeline.py) | The curated bars declaration, its settings, and the export spec. |

Private `_projections.py` compiles the spec and projects it into Dagster definitions; the examples'
Dagster code location under [`../stacks/dagster/`](../stacks/dagster) merges them.

---

## What A Run Does

A run opens one DuckLake connection, sets the catalog's write discipline, and exports the days the
DolphinDB table closed up to yesterday in the exchange's timezone. Each day commits its rows and a
`lake_export_manifest` row in one snapshot; a day whose source stamp equals its latest revision
writes nothing, a day that gained rows under new order keys appends a revision, and a day whose
exported rows changed or were removed is refused. The table and its `curated` schema are created on
the first export.

The export runs at 00:30 UTC; the research job derives its factors from the curated table at 02:00
UTC.

---

## Settings

The step reads its settings from the environment when it runs, so the code location loads without
them. A missing variable fails the step naming it; none has a built-in value.

| Variable                            | Meaning                                                        |
| ----------------------------------- | -------------------------------------------------------------- |
| `DI_EFFECT_DUCKLAKE_CATALOG`        | The DuckLake catalog connection string, from the secret store. |
| `DI_EFFECT_DUCKLAKE_DATA`           | The directory the catalog's data files are written under.      |
| `DI_EFFECT_LAKE_TIMEZONE`           | The exchange-local time zone; a day closes in it.              |
| `DI_EFFECT_LAKE_DOLPHINDB_ENDPOINT` | The DolphinDB session endpoint.                                |
| `DI_EFFECT_LAKE_DOLPHINDB_USER`     | The DolphinDB user.                                            |
| `DI_EFFECT_LAKE_DOLPHINDB_PASSWORD` | The DolphinDB password.                                        |
| `DI_EFFECT_LAKE_DOLPHINDB_DATABASE` | The DolphinDB `dfs://` database holding the bars table.        |
| `DI_EFFECT_LAKE_DOLPHINDB_TABLE`    | The DolphinDB bars table.                                      |

The timezone names the zone the visible `ts` column is read in: the lake stores instants, and a
naive DolphinDB timestamp is read in that zone.

---

## Proof

```bash
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. \
  tests/unit/examples/test_lake_export_pipelines.py
```

The acceptance in `tests/integration/di_effect_data/test_ducklake_lakehouse.py` runs the export
against a real DuckLake catalog when `DI_EFFECT_DUCKLAKE_CATALOG` and
`DI_EFFECT_DUCKLAKE_DATA` are set.
