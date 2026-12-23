---
subject: di-effect:guides:data-platform:appendix
role: reference
state: canonical
relations:
  part_of: README.md
---

# Data Platform - Appendix

This page states the rules that validation and orchestration compilation apply to the metadata keys
of the policy registry. The registry is the source: [`registry.toml`][registry-policy]. Where this
page and the registry differ, the registry holds
([DR-0034](../../decisions/dr-0034-pipeline-dsl-specification.md)).

---

## Policy DSL - Metadata Keys

The registry file [`registry.toml`][registry-policy] is the list of keys: each entry gives a key's
scope, type, purpose and example, and an enum key its values. A key is lower-case and dot-separated
and belongs to one scope: pipeline metadata or step metadata. [DSL Core](dsl.md) says how a key of
the wrong scope, a wrong type and an unknown key are reported.

The package loads the registry when it is imported, and the load refuses a field that it does not
know, at the top level, in a profile or in a key.

The registry also defines two validation profiles: `base`, which requires no key, and `governance`,
which names `audit.sink` and `ownership.team`. It declares `strict = false`, the default of every
surface that validates; a caller's `strict=` overrides it.

---

## Semantic Rules

Validation applies these rules after the type checks. Each is an error unless the line says
otherwise. The rules are in `di_effect_data.metadata.policy.scopes`.

Pipeline scope:

- `trigger.type` = `event` requires `trigger.source` and `trigger.event`; `trigger.event` without it
  is an error.
- `backfill.max_runs`, `backfill.dedup_key` or `backfill.late_policy` requires `backfill.window` or
  `backfill.event_window`. `di_effect_data.cdc.late_policy.read_late_policy` reads
  `backfill.late_policy` (`drop`, `reprocess`, `quarantine`; absent reprocesses), and
  `apply_late_policy` routes events before the watermark.
- `backfill.event_window` requires `trigger.type` = `event`; `backfill.dedup_key` requires
  `backfill.event_window`.
- For an event trigger with both windows, `backfill.event_window` overrides `backfill.window`
  (warning; error under `strict=True`).
- `backfill.max_runs` and `lifecycle.retention_days` must be positive.

Step scope:

- Under `strict=True`, `resource.uri` must be a `res://` identifier.
- A SQL step (one with `sql.dialect`, `sql.mode` or a SQL resource) requires `resource.uri`.
- A step with a DolphinDB resource requires `ddb.target.table`, and `ddb.target.table` requires
  `resource.uri`.
- Any `source.*` key requires `source.type`, and any `sink.*` key requires `sink.type`. Each kind
  then requires the keys that [Connectors and IO](connectors.md) lists.
- A `dolphindb` sink without `resource.uri` requires `sink.path`.
- A `memmap` source or sink requires `memmap.dtype` and `memmap.shape`.
- A `binlog` source requires `source.mysql.database` and `source.mysql.table`.
- `checkpoint.store.type` and `checkpoint.store.uri` require each other.
- `cache.ttl_s` must be positive, and `obs.volume.min` must not exceed `obs.volume.max`.

`sql.mode` takes `extract`, which fetches rows and is the default, or `execute`; the registry and
the SQL runner accept the same two values, and the runner refuses any other, `fetch` included.

---

## Policy Conflict Resolution

[DR-0035](../../decisions/dr-0035-orchestration-adapter-contract.md) rules that step metadata takes
precedence, that defaults apply only where metadata is missing, and that the lower of two limits
wins. The code applies this in `compile_orchestration_source`, through `resolve_step_metadata` in
`di_effect_data.policy.resolution.step`:

- Metadata is merged key by key in the order defaults, pipeline, step. Values are replaced, not
  merged.
- When `backfill.max_runs` and `resource.concurrency` are both set, `backfill.max_runs` becomes the
  lower of the two.
- When `sla.max_duration_s` is set and the step has a `timeout_s`, `sla.max_duration_s` becomes the
  lower of the two.
- For an event trigger with `backfill.window` and `backfill.event_window`, `backfill.window` is
  dropped.

A lower-bound rule reports an issue only when it lowers a value. The issue is a warning by default,
so the plan compiles with the resolved value and the issue stays on `plan.issues`; under
`strict=True` it is an error and the compilation raises `ValueError`:

```python
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_orchestration.platforms.airflow import AirflowAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source


@step(metadata={"resource.concurrency": 8, "resource.queue": "etl"})
def extract() -> list[dict[str, object]]:
    return []


spec = (
    pipeline(
        "orders_etl",
        metadata={"backfill.window": "2024-01-01/2024-01-31", "backfill.max_runs": 24},
    )
    .steps(extract)
    .schedule("0 2 * * *")
    .build()
)
compiled = compile_orchestration_source(spec, None)
task = compiled.plan.tasks[0]
assert task.metadata["backfill.max_runs"] == 8
assert task.provider_policy("airflow") == {"pool": "etl", "pool_slots": 8}
assert [issue.key for issue in compiled.plan.issues] == ["backfill.max_runs"]

payload = AirflowAdapter().export(compiled)
assert payload["tasks"][0]["policy"] == {"pool": "etl", "pool_slots": 8}
```

Two more conflicts are found when a spec is validated ([DSL Core](dsl.md)): a `schedule` together
with `trigger.type` = `event`, and a `partition.granularity` that contradicts the schedule. The
granularity of a cron schedule is inferred with `croniter` when `di-effect-data[croniter]` is
installed, and from the cron fields otherwise.

[Orchestration Adapters](adapters.md) lists how each orchestrator names the resolved values.

[registry-policy]: ../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
