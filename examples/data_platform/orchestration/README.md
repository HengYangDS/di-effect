# Orchestration Examples

`orchestration/` owns data-platform service orchestration examples that use dependency injection to
wire runtime services. Provider adapter projection for data-platform specs is demonstrated by the
quant and hot-path support modules, and those paths must compile repo-owned orchestration sources
before projection.
Public modules in this leaf are exit-code local smoke runners: `main()` returns `int`.

## Public Examples

| File                                         | Current role                                                       |
| -------------------------------------------- | ------------------------------------------------------------------ |
| [`factor_scheduler.py`](factor_scheduler.py) | Daily factor scheduler with database, cache, and storage services. |
| [`web_flask.py`](web_flask.py)               | WSGI health and metadata service.                                  |

Private `_...` directories hold implementation support for those public modules.

---

## Run

```bash
di-effect repo workflow examples --example examples.data_platform.orchestration.factor_scheduler
di-effect repo workflow examples --example examples.data_platform.orchestration.web_flask
```

---

## Related Subjects

- [`../quant/`](../quant/): quant workflows orchestrated by scheduler examples.
- [`../hot_path/`](../hot_path/): hot-path specs with Airflow and Dagster projection bundles.
- [`../../pipeline_dsl/`](../../pipeline_dsl/): pipeline semantics used before orchestration
  compilation.

---

## Compile Boundary

Any provider-facing data-platform projection must precompile the repo-owned source before calling an
adapter or projection bundle:

```python
compile_orchestration_source(...)
```

This compile boundary proves `CompiledOrchestrationSource` and projection payload shape. It does not
execute provider schedulers or persist provider state.
