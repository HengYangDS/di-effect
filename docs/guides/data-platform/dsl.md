---
subject: di-effect:guides:data-platform:dsl
role: explanation
state: canonical
relations:
  part_of: README.md
---

# Data Platform - DSL Core

A pipeline is declared with the helpers in `di_effect_data.pipeline.dsl.steps`. `pipeline(...)`
returns a `PipelineBuilder`, and `.build()` returns an immutable `PipelineSpec`. The spec is the one
input of compilation, local runs and orchestrator projections; see
[Spec, Plan, Runner](spec-plan-runner.md) for that protocol.

---

## Pipeline Model

A `PipelineSpec` holds `name`, `steps`, `edges`, `run_context`, `schedule`, `mode` (default
`batch`), `owner`, `tags` and `metadata`. A `StepSpec` holds `name`, `fn`, `deps`, `inputs`,
`outputs`, `retries`, `timeout_s`, `tags`, `metadata` and `run_context`. Both are frozen; builders
turn sequences into tuples and mappings into a `MapBackend`. Metadata is normalized where it enters
a spec: each string value is stripped, and a key whose string value is blank is dropped.

| Element | Carries                                                    |
| ------- | ---------------------------------------------------------- |
| `steps` | the callable, its name, its dataset names and its metadata |
| `edges` | the order between steps                                    |

Edges come from three places:

- A step whose `inputs` name another step's `outputs` gets an edge from that step.
- Explicit edges, set with `PipelineBuilder.edges`, `connect` or `fanout`, are merged with the
  inferred ones. These methods take step names, decorated functions or `StepSpec` values.
- When nothing is inferred and no edge is given, the steps are chained in the order they were
  listed.

The spec holds its edges sorted and without repeats, so two specs of one graph are equal.

An explicit edge that the dataset names already imply is reported as redundant: a warning, or an
error under `strict=True`.

```python
from di_effect_core.markers.injection import Param
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.plan.runner import run_pipeline_locally
from di_effect_data.runtime.context import unwrap_result

Rows = list[dict[str, object]]


@step(outputs=("raw",))
def extract(source: Param[str]) -> Rows:
    return [
        {"order_id": 1, "amount": 10.0, "source": source},
        {"order_id": 2, "amount": 15.5, "source": source},
    ]


@step(inputs=("raw",), outputs=("slim",))
def transform(rows: Param[Rows], keep_keys: Param[tuple[str, ...]]) -> Rows:
    return [{key: row[key] for key in keep_keys if key in row} for row in rows]


@step(inputs=("slim",))
def load(slim_rows: Param[Rows]) -> int:
    return len(slim_rows)


spec = (
    pipeline("orders_etl")
    .steps(extract, transform, load)
    .schedule("0 2 * * *")
    .retries(2)
    .timeout_s(1800)
    .tags("etl", "daily")
    .build()
)
assert spec.ordered_step_names() == ("extract", "transform", "load")

rows = [{"order_id": 1, "amount": 10.0, "source": "orders.csv"}]
results = run_pipeline_locally(
    spec,
    overrides={
        "source": "orders.csv",
        "rows": rows,
        "keep_keys": ("order_id",),
        "slim_rows": [{"order_id": 1}],
    },
)
assert unwrap_result(results["load"]) == 1
```

Notes:

- A step parameter needs an explicit marker (`Param[...]`, `Inject[...]`, `Value[...]` or
  `ConfigKey[...]`). A local run of a step with an unmarked parameter raises `ContractError`.
- `run_pipeline_locally` compiles the spec and runs each step through `Injector.run` in plan order.
  It returns one `Result` per step name. It does not hand one step's return value to the next: every
  `Param` value comes from `overrides`, and each step receives only the overrides its signature
  accepts.
- `unwrap_result` returns the value of a `Result` or raises when it is a failure.
- `.retries(...)` and `.timeout_s(...)` on the builder are defaults for the steps that set none.

---

## Validation

`PipelineSpec.validate(...)` returns a list of issues; `assert_valid(...)` raises `ValueError` when
any issue is an error. Compilation calls `assert_valid` first. The arguments are `registry`,
`strict` (default `None`), `profile` (default `base`) and `policy_engine`. With `strict=None` the
registry's declared `strict` decides; the packaged registry declares `strict = false`, and a
caller's `strict=True` or `strict=False` overrides it.

| Check                                                                 | Default | With `strict=True` |
| --------------------------------------------------------------------- | ------- | ------------------ |
| Duplicate step name, edge to an unknown step, cycle                   | error   | error              |
| Metadata key that is not lower-case and dot-separated                 | error   | error              |
| Metadata key that the policy registry does not hold                   | warning | error              |
| Metadata value of the wrong type, or key used in the wrong scope      | error   | error              |
| `run.context.required` is set and the spec has no `run_context`       | error   | error              |
| A `ds://` dataset in `inputs`/`outputs` without matching `dataset.id` | warning | error              |
| A `ds://` dataset in `inputs`/`outputs` without `release.version`     | warning | error              |
| `schedule` together with `trigger.type` = `event`                     | warning | error              |
| `partition.granularity` that contradicts the `schedule`               | warning | error              |

- The metadata keys, their scopes and types, and the validation profiles are defined in the [policy
  registry][registry-policy]. The profile `base` requires no key. The profile `governance` names
  `audit.sink` and `ownership.team`: a missing one is a warning, or an error under `strict=True`. A
  pipeline without metadata is checked like any other: under `governance` both keys are missing from
  it. A key whose value is blank counts as missing.
- `metadata_for_step` merges pipeline metadata and step metadata key by key, the step winning;
  values are replaced, not merged. A registered key is valid in one scope only, so the same
  registered key cannot be set on both.
- A run context is required with `run.context.required` in the metadata,
  `pipeline(..., require_run_context=True)` or `.require_run_context()`. A `RunContext` always
  carries `run_id`, `mode`, `as_of`, `market`, `asset_class`, `frequency`, `universe_id`,
  `calendar_id` and `symbology_id`.

---

## Step Helpers

`step` decorates a function. Two helpers build a `StepSpec` from metadata alone; their callable does
nothing, and the runner that reads the metadata does the work.

| Helper         | Metadata it writes                 | Use                |
| -------------- | ---------------------------------- | ------------------ |
| `extract_step` | the `source.*` mapping it is given | read from a source |
| `load_step`    | the `sink.*` mapping it is given   | write to a sink    |

Build the `source.*` and `sink.*` mappings with the helpers under `di_effect_data.io.spec`. The
connector pages describe each kind: see [Connectors](connectors/README.md).

`run_pipeline_with_io` compiles the spec and then, in plan order, reads every step that has
`source.type` through the `IOManager`, writes every step that has `sink.type`, and calls any other
step with its input datasets as positional arguments. A step's result is kept under its first output
name.

```python
from di_effect_data.io.connectors.registration.filesystem.local import register_file_io
from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.io.spec.file import file_sink
from di_effect_data.io.spec.file import file_source
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline

io_manager = IOManager()
register_file_io(io_manager)

spec = (
    pipeline("orders_etl")
    .steps(
        extract_step(
            name="extract",
            source=file_source(path="build/runtime/work/examples/data/orders.csv", fmt="csv"),
            outputs=("raw",),
        ),
        load_step(
            name="load",
            inputs=("raw",),
            sink=file_sink(path="build/runtime/work/examples/data/orders_out.csv", fmt="csv"),
        ),
    )
    .build()
)
spec_result = run_pipeline_with_io(spec, io_manager)
```

The example reads `build/runtime/work/examples/data/orders.csv` relative to the working directory,
so that file must exist.

CSV parameters for file and object-store sources and sinks:

- Default: `csv.quoting` is `none`, and with it `csv.escapechar` defaults to a backslash.
- Other keys: `csv.delimiter`, `csv.quotechar`, `csv.doublequote`, `csv.skipinitialspace`,
  `csv.lineterminator`, `csv.extrasaction`, `csv.restval`, `csv.fieldnames`, `csv.strict`.

```python
from di_effect_data.io.spec.file import file_source
from di_effect_data.pipeline.dsl.steps import extract_step

extract_step(
    name="extract",
    source=file_source(
        path="build/runtime/work/examples/data/orders.csv",
        fmt="csv",
        params={"csv.quoting": "none", "csv.escapechar": "\\"},
    ),
    outputs=("raw",),
)
```

A SQL step is a step whose own callable runs its SQL: it calls `run_sql_step` with an executor, the
path of the SQL file and the parameters. `path` takes a `res://` resource identifier, a `file://`
URI or a plain file path; `mode` is `extract`, which returns the rows, or `execute`, which runs the
statements without fetching.

```python
import sqlite3
from pathlib import Path

from di_effect_adapters.database.execution.adbc.executor import create_adbc_executor
from di_effect_adapters.database.sql.execution.dispatch import run_sql_step
from di_effect_adapters.database.sql.execution.protocols import SqlExecutor
from di_effect_core.markers.injection import Param
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.plan.runner import run_pipeline_locally
from di_effect_data.runtime.context import unwrap_result

SQL_FILE = Path("build/runtime/work/examples/data/orders_min_amount.sql").resolve()


@step(outputs=("orders",))
def extract_orders(executor: Param[SqlExecutor], min_amount: Param[int]) -> object:
    params = {"min_amount": min_amount}
    return run_sql_step(executor, path=SQL_FILE.as_uri(), params=params, mode="extract")


connection = sqlite3.connect(":memory:")
connection.execute("create table orders (id integer, amount integer)")
connection.executemany("insert into orders values (?, ?)", [(1, 5), (2, 50), (3, 500)])

spec = pipeline("orders").steps(extract_orders).build()
executor = create_adbc_executor(connection)
results = run_pipeline_locally(spec, overrides={"executor": executor, "min_amount": 10})
assert unwrap_result(results["extract_orders"]) == [(2, 50), (3, 500)]
```

The example reads `build/runtime/work/examples/data/orders_min_amount.sql` relative to the working
directory, so that file must exist; it holds the query
`select id, amount from orders where amount >= :min_amount order by id`. The
[SQL and DolphinDB](connectors/sql-and-dolphindb.md) page lists `AdbcExecutor` under the
`di-effect-adapters[adbc]` extra; here it wraps a standard `sqlite3` connection, and any other
`SqlExecutor` can take its place. A DolphinDB step is written the same way: its own callable runs
the script, for example with [`run_dolphindb_script`](connectors/sql-and-dolphindb.md#script-runner)
and a session.

The product has no source failover: no code reads a list of candidate sources or a degradation
policy.

[registry-policy]: ../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
