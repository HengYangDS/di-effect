# Research Lake Example

`research/` derives the research lake's daily bar factors from the curated lake and writes them to a
DuckLake dataset in the `research` namespace, through one daily pipeline. The module is a spec
source: it exposes `build_bar_factors_spec()`, the job's settings and its work, and does not define
`main()`. The lake's contract lives in `di_effect_data.io.storage.lakehouse` and
`di_effect_data.io.storage.ducklake`; the
[DuckLake research zone guide](../../../docs/guides/data-platform/ducklake-research-zone.md)
describes them.

## Public Example

| File                         | Current role                                                    |
| ---------------------------- | --------------------------------------------------------------- |
| [`pipeline.py`](pipeline.py) | The factor declaration, its settings, and the bar factors spec. |

Private `_projections.py` compiles the spec and projects it into Dagster definitions; the examples'
Dagster code location under [`../stacks/dagster/`](../stacks/dagster) merges it.

---

## What A Run Does

A run reads the export manifest's latest revision per day for `curated.bars`, which the
[lakehouse example](../lakehouse/README.md) exports. For each listed day whose recorded source
digest or factor version differs from the manifest's latest fingerprint for the day and the job's
version, it first computes the day's lake partition stamp from `curated.bars` and compares it with
the revision's stamp; a mismatch fails the run naming the day before anything is written. It then
computes one row per instrument with DuckDB over `curated.bars` itself: return, realised
volatility, volume, amount, VWAP and the cross-sectional z-score of the return, with the day's
source digest and the factor version, and the input pin of the run: `source_catalog` and
`source_snapshot`, the catalog alias and the catalog snapshot it read at. It replaces those days
in `research.bar_factors_daily`, one batch at a time, each in its own transaction, creating the
table in the `research` namespace when absent. A day the manifest does not list is never read. An advanced catalog snapshot alone
recomputes nothing, and a run with nothing to write adds no snapshot. A table of the earlier shape
(`source_revision`, `source_fingerprint`) is not read by the job; drop it or write the dataset under
a new name before running.

A run writes its days in batches whose manifest bars fit `BATCH_BARS` (20 million bars; a day
larger than that runs alone), one transaction per batch, so a full recompute holds one batch in
memory at a time. A batch that fails leaves the batches before it written, and the next run writes
only the days that remain. Each row carries the snapshot of the transaction that wrote it.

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
| `DI_EFFECT_DUCKLAKE_CATALOG` | The DuckLake catalog connection string, from the secret store. |
| `DI_EFFECT_DUCKLAKE_DATA`    | The directory the catalog's data files are written under.      |

The job runs at 02:00 UTC, after the lake export at 00:30, so a day the export committed is derived
the same morning.

---

## Proof

```bash
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. \
  tests/unit/examples/test_research_pipelines.py
```

The acceptance in `tests/integration/examples/test_research_factor_job.py` runs against a real
catalog when `DI_EFFECT_DUCKLAKE_CATALOG` and `DI_EFFECT_DUCKLAKE_DATA` are set, and needs the
`duckdb` and `pyarrow` extras of the test environment.
