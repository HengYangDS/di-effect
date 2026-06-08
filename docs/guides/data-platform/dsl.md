# Data Platform - DSL Core

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Guides Index](../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](README.md#data-platform---overview)

## Contents

- [Contract Clarifications - DSL + Adapter](#contract-clarifications---dsl--adapter)
- [Canonical Pipeline Model](#canonical-pipeline-model)
- [Minimal DSL and Execution](#minimal-dsl-and-execution)
- [Result Handling Policy](#result-handling-policy)

---

## Contract Clarifications - DSL + Adapter

- **Profile selection**: Adapter config overrides CI config; default profile is base when unset.
- **Strictness boundary**: CI validates strictly; runtime warns and preserves unknown keys.
- **Metadata precedence**: Step metadata overrides pipeline metadata by key; values replace (no
  deep-merge).
- **Conflict rules**: Conflict resolution is deterministic; see Policy Conflict Resolution (Policy
  Conflict Resolution) in [Policy Conflict Resolution](appendix.md#policy-conflict-resolution).
- **Runtime context**: AdapterContext fields are normalized and do not invent missing values.
- **RunContext**: PIT-sensitive runs require explicit `run_context` (no env-based `as_of`); enforce
  with `run.context.required=true`, `pipeline(..., require_run_context=True)`, or
  `.require_run_context()`; see
  [Data Platform - Platform Service Map][guide-data-platform-service-map].

---

## Canonical Pipeline Model

> **Goal**: A stable, orchestrator-neutral representation for compilation and export.

Key takeaways:

- Specs are immutable and hash-stable.
- `edges` define topology; DI dependencies are derived from `fn` signatures (via Computation.dep).
- Edges are canonical, but the DSL can omit explicit edges when `inputs/outputs` already imply the
  same graph.
- `metadata` is the policy carrier.

Why both `steps` and `edges` (MECE boundary):

| Element | SSOT for         | Carries                                | Missing if removed                              |
| ------- | ---------------- | -------------------------------------- | ----------------------------------------------- |
| `steps` | Node definitions | `fn`, `name`, metadata, inputs/outputs | Cannot configure nodes or validate policies     |
| `edges` | Graph topology   | execution order + fanout               | Cannot express dependencies or scheduling order |

```python
from typing import Dict, List

from di_effect_data.pipeline.dsl.steps import pipeline, step


class Config:
    def __init__(self, source: str = "orders.csv") -> None:
        self.source = source


class Rules:
    def __init__(self, keep_keys: List[str]) -> None:
        self.keep_keys = keep_keys


Rows = List[Dict[str, object]]


class Warehouse:
    def __init__(self) -> None:
        self.rows: Rows = []

    def write(self, rows: Rows) -> int:
        self.rows.extend(rows)
        return len(rows)


@step
def extract(configuration: Config) -> Rows:
    return [
        {"order_id": 1, "amount": 10.0, "source": configuration.source},
        {"order_id": 2, "amount": 15.5, "source": configuration.source},
    ]


@step
def transform(rows: Rows, rules: Rules) -> Rows:
    return [{key: row[key] for key in rules.keep_keys if key in row} for row in rows]


@step
def load(rows: Rows, warehouse: Warehouse) -> int:
    return warehouse.write(rows)


etl = (
    pipeline("orders_etl")
    .steps(extract, transform, load)
    .schedule("0 2 * * *")
    .retries(2)
    .timeout_s(1800)
    .tags("etl", "daily")
)
```

Notes:

- `StepSpec.fn` is typically `@di.injectable` (Result-returning) or `@di.pure` (pure) and can be
  wrapped as Computation.
- DI dependencies are inferred from `fn` (Computation.dep); `edges` is the pipeline graph.
- `inputs/outputs` are dataset ids for lineage and scheduling.
- When `inputs/outputs` include dataset ids, set `metadata.dataset.id` (matching one of them) and
  `metadata.release.version`.
- `metadata` holds extension policies.
- `run_context` is required for PIT and multi-market determinism (calendar/symbology/universe).
- `run_context` should include `calendar_id`, `symbology_id`, and `universe_id` when reference
  services are enabled.
- Spec/Plan/Runner execution protocol: see
  [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md).
- `PipelineSpec`/builders infer edges from `inputs/outputs` and merge with explicit edges; if none
  are inferred or provided, the spec auto-chains steps in order (linear ETL).
- `PipelineBuilder.edges/connect/fanout` accept step references (callables or StepSpec) to avoid
  repeating string names.
- Fan-out is modeled by multiple `load_step` nodes sharing the same upstream dataset; explicit edges
  are optional and reserved for non-IO control deps.
- Ownership is expressed via `ownership.*` in metadata to align with the policy registry SSOT.
- Policy DSL - Metadata Keys in [Policy DSL - Metadata Keys](appendix.md#policy-dsl---metadata-keys)
  is the documentation mirror; optional exports are derived from the policy registry
  ([packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml][registry-policy-registry-config]).
- Builders normalize lists to tuples and maps to MapBackend for hash stability.

---

## Minimal DSL and Execution

> **Goal**: Minimal application code; metadata acts as code-as-config.

Key takeaways:

- Steps are plain functions with DI; metadata carries policy.
- The same PipelineSpec powers local, orchestrated, and distributed runs.
- Lineage is declared explicitly via `inputs/outputs`.
- Prefer helpers under `di_effect_data.io.spec.*` for `source.*`/`sink.*` metadata (SSOT for IO
  shapes).
- Canonical DSL examples live in [Canonical Examples](appendix.md#canonical-examples); snippets here
  are illustrative.

```python
from typing import Dict, List

from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step


class Config:
    def __init__(self, source: str = "orders.csv") -> None:
        self.source = source


Rows = List[Dict[str, object]]


@step(name="extract", retries=2, timeout_s=300, tags=("etl",))
def extract(configuration: Config) -> Rows:
    return [{"order_id": 1, "amount": 10.0, "source": configuration.source}]


spec = pipeline("orders_etl").steps(extract).build()
```

Rules:

- Steps are plain functions with explicit DI markers in type annotations. Keep them small and
  composable, and isolate side effects in providers.
- Pipeline metadata is attached in code and exported to adapters. External config is optional and
  mapped into typed models (ADR-021).
- Step metadata maps to StepSpec fields. Tags should be stable identifiers; use `metadata` for
  quality, catalog, or backfill policies.
- Use `inputs/outputs` for lineage and scheduling.

Example step metadata:

```python
from di_effect_data.pipeline.dsl.steps import pipeline, sql_step

etl = pipeline("orders_sql").steps(
    sql_step(
        name="extract_orders",
        resource_uri="res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
        dialect="postgres",
        outputs=("orders_raw",),
    )
)
```

Execution paths:

- Local: Injector/AsyncInjector.
- Orchestrated: adapter export (Airflow/Dagster/Prefect/DolphinScheduler).
- Distributed: Dask/Ray.

The same PipelineSpec powers all paths.

Data passing modes:

| Mode                   | Data Flow                         | Orchestrator Fit | Notes                      |
| ---------------------- | --------------------------------- | ---------------- | -------------------------- |
| Materialized (default) | Read/write datasets               | All              | Use storage or IO managers |
| In-memory (local)      | Pass Python objects               | Local only       | Not safe across processes  |
| Hybrid                 | Small in memory, large in storage | Limited          | Validate payload size      |
| Remote references      | Futures or object refs            | Dask, Ray        | Avoid large pickles        |

Notes:

- `inputs/outputs` are dataset ids for lineage and scheduling.
- When `inputs/outputs` include dataset ids, set `metadata.dataset.id` (matching one of them) and
  `metadata.release.version`.
- Task arguments express edges in the execution graph.
- IO managers or object refs carry data.
- In-memory passing is for local debugging only.
- Source resilience patterns: see
  [Data Platform - Source Resilience
  Cheatsheet][guide-connectors-data-platform-source-resilience-cheatsheet].

Minimal IO runner shortcut:

```python
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.io.spec.file import file_sink, file_source
from di_effect_data.pipeline.dsl.steps import extract_step, load_step, pipeline
from di_effect_data.io.connectors.registration.filesystem.local import register_file_io

io_manager = IOManager()
register_file_io(io_manager)

spec = (
    pipeline("orders_etl")
    .steps(
        extract_step(
            name="extract",
            source=file_source(path="var/data/examples/orders.csv", fmt="csv"),
            outputs=("raw",),
        ),
        load_step(
            name="load",
            inputs=("raw",),
            sink=file_sink(path="var/data/examples/orders_out.csv", fmt="csv"),
        ),
    )
    .build()
)
spec_result = run_pipeline_with_io(spec, io_manager)
```

CSV params (file/object store):

- Defaults: `csv.quoting=none` and `csv.escapechar=\` to handle embedded commas without quoting.
- Optional keys: `csv.delimiter`, `csv.quotechar`, `csv.doublequote`, `csv.skipinitialspace`,
  `csv.lineterminator`, `csv.extrasaction`, `csv.restval`, `csv.fieldnames`, `csv.strict`.

Example:

```python
from di_effect_data.io.spec.file import file_source
from di_effect_data.pipeline.dsl.steps import extract_step

extract_step(
    name="extract",
    source=file_source(
        path="var/data/examples/orders.csv",
        fmt="csv",
        params={"csv.quoting": "none", "csv.escapechar": "\\"},
    ),
    outputs=("raw",),
)
```

### Minimal App Templates - Code-as-Config

> **Goal**: Keep application code minimal while preserving policy control.

Key takeaways:

- Scripts live in files; pipelines reference ids/paths only.
- IO, credentials, retries, and policy live in metadata or adapters.
- External config drives environment differences.

| Pattern        | App code                     | Metadata focus                                      | Best fit                |
| -------------- | ---------------------------- | --------------------------------------------------- | ----------------------- |
| SQL extract    | `sql_step`                   | `SQL_*`, `outputs`                                  | RDBMS to file/warehouse |
| ELT in-db      | `dolphindb_step`             | `DDB_*`, `inputs/outputs`                           | in-db transforms        |
| Extract + load | `extract_step` + `load_step` | `source.*`, `sink.*`                                | file/API ingestion      |
| Multi-source   | `extract_step` + `sql_step`  | `source.*`, `source.candidates`, `source.degrade.*` | primary + backup fusion |
| Multi-sink     | `load_step` + shared outputs | `sink.*` per step                                   | dual persistence        |

Minimal in-db ELT (DolphinDB):

```python
from di_effect_data.metadata.keys.database import DDB_TARGET_TABLE
from di_effect_data.pipeline.dsl.steps import pipeline, dolphindb_step

ddb = pipeline("orders_elt").steps(
    dolphindb_step(
        name="derive_orders",
        resource_uri="res://di-effect/examples/ddb/examples/orders/derive_orders@v1",
        inputs=("ods_orders",),
        outputs=("dwd_orders_detail",),
        metadata={DDB_TARGET_TABLE: "orders_detail"},
    )
)
```

Minimal multi-source fusion:

```python
from di_effect_data.io.spec.database.rdbms.source import rdbms_source
from di_effect_data.io.spec.object_store import s3_source
from di_effect_adapters.database.sql.keys import SQL_DIALECT
from di_effect_adapters.database.sql.keys import SQL_MODE
from di_effect_data.pipeline.dsl.steps import pipeline, extract_step, sql_step

PRIMARY = rdbms_source(table="orders")
PRIMARY.update(
    {
        "resource.uri": "res://di-effect/examples/sql/postgres/examples/orders/orders_primary@v1",
        SQL_DIALECT: "postgres",
        "source.candidates": ["s3://raw/orders_backup"],
        "source.failover.mode": "auto",
        "source.degrade.policy": "last_success",
        "source.degrade.max_staleness_s": 86400,
    }
)

BACKUP = s3_source(uri="s3://raw/orders_backup", fmt="parquet")

fusion = pipeline("orders_fusion").steps(
    extract_step(name="extract_primary", source=PRIMARY, outputs=("orders_a",)),
    extract_step(name="extract_backup", source=BACKUP, outputs=("orders_b",)),
    sql_step(
        name="merge_orders",
        resource_uri="res://di-effect/examples/sql/postgres/examples/orders/merge_orders@v1",
        dialect="postgres",
        inputs=("orders_a", "orders_b"),
        outputs=("orders_curated",),
        metadata={
            SQL_MODE: "execute",
            "sink.mode": "merge",
            "backfill.dedup_key": "order_id",
        },
    ),
)
```

Notes:

- Env config should supply dataset registry, secrets, and `source.*`/`sink.*`.
- Script ids and hashes are pinned via `release.version` metadata.

Minimal TriggerSpec (shape):

```python
from typing import Optional

from attrs import field
from attrs import frozen
from di_effect_core.runtime.maps.backend import MapBackend
from di_effect_core.runtime.maps.backend import map_backend


@frozen(slots=True)
class TriggerSpec:
    type: str
    source: Optional[str] = None
    event: Optional[str] = None
    metadata: MapBackend[str, object] = field(
        factory=map_backend, converter=map_backend
    )
```

Notes:

- This shape is referenced by event triggers and adapter mappings.

---

## Result Handling Policy

> **Goal**: Standardize how Result maps to task status.

Key takeaways:

- `Success` maps to task success (return value).
- `Failure` maps to task failure (raise or mark failed depending on orchestrator).
- Framework errors are raised immediately.

Example policy wrapper:

```python
from typing import Dict, Optional

from di_effect_core.injector.variants.core import Injector
from di_effect_data.pipeline.plan.compiler import validate_spec
from di_effect_data.pipeline.spec.core import PipelineSpec


def run_pipeline_locally(
    spec: PipelineSpec,
    overrides: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    injector = Injector()
    overrides = overrides or {}
    order = validate_spec(spec)
    step_map = {s.name: s for s in spec.steps}
    results = {}
    for step_name in order:
        results[step_name] = injector.run(step_map[step_name].fn, **overrides)
    return results
```

Notes:

- Keep `unwrap_result` in a shared helper (for example `di_effect_data.runtime`).
- Adapters should call the helper before returning to the orchestrator.
- Use the wrapper when the orchestrator expects exceptions for failure.

[guide-connectors-data-platform-source-resilience-cheatsheet]: connectors.md#data-platform---source-resilience-cheatsheet
[guide-data-platform-service-map]: data-platform-overview.md#platform-service-map
[registry-policy-registry-config]: ../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
