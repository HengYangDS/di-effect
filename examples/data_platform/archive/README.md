# Archive Lake Example

`archive/` declares the bars dataset of the frozen archive lake and the one daily pipeline that
checks it: reconciliation recomputes every listed partition with DuckDB and reports any that
disagrees with the manifest, without changing the archive. The archive accepts no new export; new
history goes to the lake's curated namespace through the
[lakehouse example](../lakehouse/README.md). The module is a spec source: it exposes a
`build_archive_reconcile_spec()` function and the step body, and does not define `main()`. The
archive's contract lives in `di_effect_data.io.storage.archive`; the
[archive lake guide](../../../docs/guides/data-platform/archive-lake.md) describes it.

## Public Example

| File                         | Current role                                                |
| ---------------------------- | ----------------------------------------------------------- |
| [`pipeline.py`](pipeline.py) | The bars declaration, its settings, and the reconcile spec. |

Private `_projections.py` compiles the spec and projects it into Dagster definitions; the examples'
Dagster code location under [`../stacks/dagster/`](../stacks/dagster) merges them.

---

## Settings

The step reads its settings from the environment when it runs, so the code location loads without
them. A missing variable fails the step naming it; none has a built-in value.

| Variable                 | Meaning                                               |
| ------------------------ | ----------------------------------------------------- |
| `DI_EFFECT_ARCHIVE_ROOT` | The archive root; the dataset lives in `<root>/bars`. |

The reconciliation runs at 01:30 UTC and fails its run when any partition disagrees with the
manifest. It is read-only: the archive root may be mounted read-only, and a partition it reports
stays in place and listed.

`BARS_ARCHIVE` must match the manifest the files were written with; reconciliation refuses a
manifest written for another declaration by naming the dataset.

---

## Proof

```bash
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. \
  tests/unit/examples/test_archive_pipelines.py
```
