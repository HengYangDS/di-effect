# Pipeline DSL Examples

`pipeline_dsl/` owns examples for declarative pipeline construction. It demonstrates step
declaration, graph construction, strict validation, and the Spec/Plan/Runner boundary.

## Public Examples

| File                                                                                         | Focus                                               |
| -------------------------------------------------------------------------------------------- | --------------------------------------------------- |
| [`pipeline_hello_world.py`](pipeline_hello_world.py)                                         | Minimal pipeline specification.                     |
| [`pipeline.py`](pipeline.py)                                                                 | Pipeline graph export, metadata, and strict issues. |
| [`pipeline_steps.py`](pipeline_steps.py)                                                     | Step decorator patterns.                            |
| [`spec_plan_runner.py`](spec_plan_runner.py)                                                 | Spec, plan, and runner separation.                  |
| [`notebooks/quickstart/first-pipeline.ipynb`](notebooks/quickstart/first-pipeline.ipynb)     | Interactive first pipeline.                         |
| [`notebooks/quickstart/runtime-patterns.ipynb`](notebooks/quickstart/runtime-patterns.ipynb) | Runtime pipeline patterns.                          |

Private `_...` directories hold implementation support for the public modules in this subject.

## Run

```bash
python -m examples.pipeline_dsl.pipeline_hello_world
python -m examples.pipeline_dsl.pipeline
python -m examples.pipeline_dsl.spec_plan_runner
```

## Related Subjects

- [`../core/`](../core): core DI, `Result`, and `Effect` examples used by pipeline code.
- [`../data_platform/`](../data_platform): data-platform examples built on pipeline semantics.
