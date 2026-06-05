# Orchestration Examples

`orchestration/` owns data-platform examples for service orchestration with dependency injection.

## Public Examples

| File                                         | Focus                                                              |
| -------------------------------------------- | ------------------------------------------------------------------ |
| [`factor_scheduler.py`](factor_scheduler.py) | Daily factor scheduler with database, cache, and storage services. |
| [`web_flask.py`](web_flask.py)               | WSGI health and metadata service.                                  |

Private `_...` directories hold implementation support for those public modules.

## Run

```bash
di-effect repo workflow examples --example examples.data_platform.orchestration.factor_scheduler
di-effect repo workflow examples --example examples.data_platform.orchestration.web_flask
```

## Related Subjects

- [`../quant/`](../quant/): quant workflows orchestrated by scheduler examples.
- [`../../pipeline_dsl/`](../../pipeline_dsl/): pipeline semantics used by orchestration adapters.

## Projection Contract

Orchestration projection examples precompile sources before adapter projection:

```python
compile_orchestration_source(...)
```
