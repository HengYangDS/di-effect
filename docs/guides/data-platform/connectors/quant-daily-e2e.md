---
subject: di-effect:guides:data-platform:connectors:quant-daily-e2e
role: how-to
state: canonical
relations:
  part_of: README.md
---

# Data Platform - Quant Daily E2E

The quant daily example is one pipeline that runs end to end against real services: daily snapshots
in MySQL, change events derived from them, a point-in-time zipper history, a cross-sectional factor,
and file outputs. With DolphinDB switched on it also writes the history and the factor to a
DolphinDB server and computes the factor there.

The example is
[`examples/data_platform/quant/daily_factor_pipeline.py`][example-daily-factor-pipeline]. It is an
example with service tests, not a product feature.

---

## Flow

```mermaid
flowchart LR
  Start([MySQL snapshot]) --> Diff["Change events"]
  Diff --> Zipper["Zipper merge"]
  Zipper --> Factor["Factor"]
  Factor --> Csv["CSV and JSON files"]
  Zipper --> Ddb["DolphinDB (optional)"]
  Factor --> Ddb
```

- Source: daily snapshots in MySQL, written with `REPLACE INTO` so that later rows overwrite earlier
  ones.
- Change events: the difference between two snapshots gives create and update events with a stable
  sequence.
- Zipper: every version of a row is kept with `valid_from_ts` and `valid_to_ts`; a query as of a
  time selects `valid_from_ts <= as_of < valid_to_ts`.
- Factor: the daily return of each symbol and its z-score across symbols, as of 16:00 of the trade
  date. A row inserted after that time has no factor.
- Without DolphinDB the factor is computed in Python.

| Table in DolphinDB                  | Holds                  | Columns                                                      |
| ----------------------------------- | ---------------------- | ------------------------------------------------------------ |
| `dfs://ods/a_share_daily_zipper`    | the zipper history     | key, payload, `valid_from_ts`, `valid_to_ts`, current marker |
| `dfs://factor/a_share_factor_daily` | the factor of each day | `trade_date`, `symbol`, `ret`, `zscore`                      |

| File                                           | Holds                                     |
| ---------------------------------------------- | ----------------------------------------- |
| `a_share_daily_zipper.json`                    | the zipper rows                           |
| `a_share_factor_daily.csv`, `.json`            | the factor rows                           |
| `cdc_checkpoint.json`, `cdc_watermark.json`    | the resume point and the watermark        |
| `factor_stats.json`                            | mean, deviation and count of the factor   |
| `quality_snapshot.json`, `quality_factor.json` | row-count and schema checks of both steps |

The pipeline is built by `_build_quant_daily_pipeline` in
`examples/data_platform/quant/_daily_factor_pipeline/_pipeline/pipelines.py`. It requires a run
context, has the schedule `@daily`, and chains extract, quality, change events, zipper merge,
factor, quality and eight load steps.

---

## DolphinDB Script

The factor logic for the server is the resource
`res://di-effect/examples/ddb/examples/quant-scenarios/quant-factor-daily@v1`. It defines
`calc_daily_factor_asof` and `calc_daily_factor` and ends with an expression, because the script
runner raises on a script that returns nothing (see [SQL and DolphinDB](sql-and-dolphindb.md)).

The example runs the script with an empty parameter mapping, creates the tables with `session.run`,
uploads a DataFrame with `session.upload` and inserts it with a `tableInsert`.

---

## Run

The example needs MySQL. Start the [integration stack][tools-integration] first; add the Compose
profile `heavy` for DolphinDB.

```bash
python -m examples.data_platform.quant.daily_factor_pipeline
```

Settings, all read from the environment:

| Variable                                                                                | Meaning                                                                                      |
| --------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| `DI_EFFECT_IT_MYSQL_HOST`, `DI_EFFECT_IT_MYSQL_PORT`                                    | where MySQL listens                                                                          |
| `DI_EFFECT_IT_MYSQL_USER`, `DI_EFFECT_IT_MYSQL_PASSWORD`, `DI_EFFECT_IT_MYSQL_DATABASE` | the account and the database                                                                 |
| `DI_EFFECT_E2E_USE_DOLPHINDB`                                                           | `1` switches DolphinDB on (default off)                                                      |
| `DI_EFFECT_IT_DOLPHINDB_URL`                                                            | host and port of DolphinDB (default port 8848)                                               |
| `DI_EFFECT_IT_DOLPHINDB_USER`, `DI_EFFECT_IT_DOLPHINDB_PASSWORD`                        | the DolphinDB account                                                                        |
| `DI_EFFECT_E2E_RESET_DOLPHINDB`                                                         | reset the two tables before the run (default on)                                             |
| `DI_EFFECT_E2E_ARTIFACTS_DIR`                                                           | where the files go, one directory per trade date (default `build/runtime/work/examples/e2e`) |
| `DI_EFFECT_E2E_KEEP_ARTIFACTS`                                                          | keep the files after the run (default: they are removed)                                     |

A MySQL variable that the environment does not set is taken from
[`tools/integration/integration.env`][env-integration].

The service tests run the example and check its result:

- `uv run nox -s services` runs [`tests/services/e2e/test_quant_daily_e2e.py`][test-quant-daily-e2e]
  against MySQL, with DolphinDB off.
- `uv run nox -s services -- tests/services/heavy` runs
  `tests/services/heavy/test_quant_daily_dolphindb.py`, which also reads the two tables back from
  the server.

Both tests expect 6 rows read, 4 change events, 9 zipper rows and 5 factor rows.

---

## Orchestrator Projections

The same pipeline is compiled once and projected for the four orchestrators. The repository has no
stack for any of them; the projections are built and checked by unit tests, and no test runs them in
an orchestrator.

```python
from examples.data_platform.quant._daily_factor_pipeline._orchestration import (
    build_quant_daily_compiled_source,
)
from examples.data_platform.quant._daily_factor_pipeline._projections import (
    build_quant_daily_dolphinscheduler_projection_bundle,
)

compiled = build_quant_daily_compiled_source(trade_date="2026-01-02")
assert compiled.plan.name == "a_share_daily_e2e"

bundle = build_quant_daily_dolphinscheduler_projection_bundle(trade_date="2026-01-02")
assert bundle.projection("definition")["name"] == "a_share_daily_e2e"
```

Run it from the repository root, where the `examples` package and the resource packs are found.

`build_quant_daily_compiled_source` calls `compile_orchestration_source(spec, None)`, which reads
the registry's default, `strict = false`, so a validation warning stays on `plan.issues` rather than
raising, while an error raises; every projection helper starts from that compiled source. See
[Orchestration Adapters](../adapters.md).

- Airflow: `examples/data_platform/stacks/airflow/quant_daily/dag.py` builds the DAG. Each task
  hands its result to the next through XCom. A result larger than `DI_EFFECT_AIRFLOW_XCOM_MAX_BYTES`
  (default 48000) is written to a file and only a reference is passed;
  `DI_EFFECT_AIRFLOW_XCOM_EXTERNAL_DIR` names the directory and `DI_EFFECT_AIRFLOW_XCOM_TTL_HOURS`
  removes older run directories.
- Dagster: `examples/data_platform/stacks/dagster/repository.py` builds the definitions.
- Prefect: `python -m examples.data_platform.stacks.prefect.quant_daily_flow` has the commands
  `run`, which needs the Prefect SDK, and `deploy`.
- DolphinScheduler: `python -m examples.data_platform.stacks.dolphinscheduler.quant_daily_export`
  writes a definition; `--base-url`, `--project-code` and `--token` (or `DI_EFFECT_DS_BASE_URL`,
  `DI_EFFECT_DS_PROJECT_CODE`, `DI_EFFECT_DS_TOKEN`) add the request data for a server.
  `quant_daily_register` in the same package publishes the definition to the server named by
  `DOLPHINSCHEDULER_BASE_URL`, `DOLPHINSCHEDULER_USER` and `DOLPHINSCHEDULER_PASSWORD`.

[env-integration]: ../../../../tools/integration/integration.env
[example-daily-factor-pipeline]: ../../../../examples/data_platform/quant/daily_factor_pipeline.py
[test-quant-daily-e2e]: ../../../../tests/services/e2e/test_quant_daily_e2e.py
[tools-integration]: ../../../../tools/integration/README.md
