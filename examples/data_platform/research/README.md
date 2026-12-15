# Research Lake Example

`research/` derives the research lake's daily bar factors from the archive lake and writes them to a
DuckLake dataset, through one daily pipeline. The module is a spec source: it exposes
`build_bar_factors_spec()`, the job's settings and its work, and does not define `main()`. The
research zone's contract lives in `di_effect_data.io.storage.ducklake`; the
[DuckLake research zone guide](../../../docs/guides/data-platform/ducklake-research-zone.md)
describes it.

## Public Example

| File                         | Current role                                                  |
| ---------------------------- | ------------------------------------------------------------- |
| [`pipeline.py`](pipeline.py) | The job's settings, its derivation, and the bar factors spec. |

Private `_projections.py` compiles the spec and projects it into Dagster definitions; the examples'
Dagster code location under [`../stacks/dagster/`](../stacks/dagster) merges it.

---

## What A Run Does

A run reads the bars archive's manifest and derives only the days it lists. For each listed day
whose checksum or factor version differs from what the dataset records, it first runs the archive's
own partition check, then computes one row per instrument with DuckDB over the day's files: return,
realised volatility, volume, amount, VWAP and the cross-sectional z-score of the return, with the
day's checksum and the factor version. It replaces those days in one transaction. A run with nothing
to write adds no snapshot.

Two runs that overlap, from Dagster or from a notebook, cannot both commit: replacing a day deletes
before it inserts, and DuckLake refuses one of two transactions that delete from and insert into one
table at once. The refused run starts again from what the other wrote.

Raise `FACTOR_VERSION` when the derivation changes. The next run recomputes every listed day, and
the earlier version stays readable by pinning a snapshot before that run.

---

## Settings

The step reads its settings from the environment when it runs, so the code location loads without
them. A missing variable fails the step naming it; none has a built-in value.

| Variable                     | Meaning                                                        |
| ---------------------------- | -------------------------------------------------------------- |
| `DI_EFFECT_ARCHIVE_ROOT`     | The archive root; the bars live in `<root>/bars`.              |
| `DI_EFFECT_DUCKLAKE_CATALOG` | The DuckLake catalog connection string, from the secret store. |
| `DI_EFFECT_DUCKLAKE_DATA`    | The directory the catalog's data files are written under.      |

The job runs at 02:00 UTC, after the archive's reconciliation at 01:30, so a day reconciliation
unlists that night is not derived.

---

## Proof

```bash
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. \
  tests/unit/examples/test_research_pipelines.py
```

The acceptance in `tests/integration/examples/test_research_factor_job.py` runs against a real
catalog when `DI_EFFECT_DUCKLAKE_CATALOG` and `DI_EFFECT_DUCKLAKE_DATA` are set, and needs the
`archive` extra of `di-effect-data`.
