# Archive Lake Example

`archive/` declares the bars dataset of the archive lake and the two daily pipelines that keep it:
one exports every closed day from DolphinDB into Parquet, the other reconciles the archive with
DuckDB. The module is a spec source: it exposes `build_*_spec()` functions and the two step bodies,
and does not define `main()`. The archive's contract lives in `di_effect_data.io.storage.archive`;
the [archive lake guide](../../../docs/guides/data-platform/archive-lake.md) describes it.

## Public Example

| File                         | Current role                                                            |
| ---------------------------- | ----------------------------------------------------------------------- |
| [`pipeline.py`](pipeline.py) | The bars declaration, its settings, and the export and reconcile specs. |

Private `_projections.py` compiles both specs and projects them into Dagster definitions; the
examples' Dagster code location under [`../stacks/dagster/`](../stacks/dagster) merges them.

---

## Settings

Each step reads its settings from the environment when it runs, so the code location loads without
them. A missing variable fails the step naming it; none has a built-in value.

| Variable                               | Meaning                                                  |
| -------------------------------------- | -------------------------------------------------------- |
| `DI_EFFECT_ARCHIVE_ROOT`               | The archive root; the dataset lives in `<root>/bars`.    |
| `DI_EFFECT_ARCHIVE_TIMEZONE`           | The IANA zone in which a trading day closes.             |
| `DI_EFFECT_ARCHIVE_DOLPHINDB_ENDPOINT` | The warehouse as `host:port`.                            |
| `DI_EFFECT_ARCHIVE_DOLPHINDB_USER`     | The warehouse user.                                      |
| `DI_EFFECT_ARCHIVE_DOLPHINDB_PASSWORD` | Its password, supplied by the deployment's secret store. |
| `DI_EFFECT_ARCHIVE_DOLPHINDB_DATABASE` | The `dfs://` database holding the bars table.            |
| `DI_EFFECT_ARCHIVE_DOLPHINDB_TABLE`    | The bars table.                                          |

The export runs at 00:30 UTC and archives every day up to yesterday in the configured zone that the
archive does not list yet, so a missed run catches up and a quarantined day is written again. The
reconciliation runs at 01:30 UTC and fails its run when any partition disagrees with the manifest.
Adjust the two cron expressions in `pipeline.py` to the warehouse's closing time.

`BARS_ARCHIVE` must match the warehouse table: the source compares the declared kinds with the
table's column types before it reads anything, and refuses a mismatch by naming the column.

---

## Proof

```bash
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. \
  tests/unit/examples/test_archive_pipelines.py
```
