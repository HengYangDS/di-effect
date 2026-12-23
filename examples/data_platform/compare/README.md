# Two-Source Compare Example

`compare/` keeps two vendors' daily bars as claims in the lake, compares every day they hold, and
publishes the admitted values together with the verdicts that admit them. The module is a spec
source: it exposes `build_daily_compare_spec()`, the job's two steps and its tables, and does not
define `main()`. The parts live in `di_effect_data.contract` and
`di_effect_data.io.storage.lakehouse`; the
[DuckLake research zone guide](../../../docs/guides/data-platform/ducklake-research-zone.md#publish-a-compares-verdicts)
describes them.

## Public Example

| File                         | Current role                                            |
| ---------------------------- | ------------------------------------------------------- |
| [`pipeline.py`](pipeline.py) | The compare's tables, its two steps and the daily spec. |

Private `_projections.py` compiles the spec and projects it into Dagster definitions; the examples'
Dagster code location under [`../stacks/dagster/`](../stacks/dagster) merges it.

---

## What A Run Does

1. `land_vendor_claims` appends the vendors' claims to `raw.daily_bar_claims`, known from the time of
   the run. A claim that is stored already is not stored again.
2. `publish_daily_bars` takes each trading day that the claims' keys name; a key is
   `instrument|trading day`. At one snapshot it reads the claims of the day's keys and their last
   verdicts, and compares the two vendors at the present time. An admitted day that differs
   from what is published is appended to `curated.daily_bars` in the same commit as its verdicts. When
   the claims change before that commit, the day is read and compared again.

A day that is not admitted publishes nothing and does not hold back the others. The step then fails
and names each such day with its reasons:

| Outcome               | When                                                                                 |
| --------------------- | ------------------------------------------------------------------------------------ |
| `block (<reasons>)`   | The compare did not pass the day.                                                    |
| `block (withdrawn …)` | Both vendors deleted a key that is published. Its published value stays.             |
| `error (<exception>)` | The day could not be judged or written, as when a close has more than four decimals. |

A run in which nothing changed adds no snapshot. A run that finds no claims fails.

A value is never overwritten. A revision appends a row with a later `known_from`, and every row
names its verdict in `verdict_id`:

```sql
SELECT * FROM lake.curated.daily_bars
QUALIFY row_number() OVER (PARTITION BY trading_day, instrument ORDER BY known_from DESC) = 1
```

---

## The Sample Day

The vendors are the two rows each of [`quant/daily_two_source.py`](../quant/daily_two_source.py).
They differ on one close, so the first run fails with `2026-01-02 block (difference)`. Append the
correction, with `catalog` and `data_path` as in the settings below, and the next run publishes the
day:

```python
from di_effect_data.io.storage.ducklake import connect_ducklake
from di_effect_data.io.storage.lakehouse.claims import append_claims
from examples.data_platform.compare.pipeline import DAILY_BARS, utc_now
from examples.data_platform.quant._daily_two_source.steps import build_close_correction

connection = connect_ducklake(catalog=catalog, data_path=data_path)
now = utc_now()
append_claims(
    connection,
    DAILY_BARS.claims,
    [{**build_close_correction(), "ingested_at": now, "known_from": now}],
)
```

---

## Settings

The steps read `DI_EFFECT_DUCKLAKE_CATALOG` and `DI_EFFECT_DUCKLAKE_DATA` when they run, as the
[research example](../research/README.md#settings) does. The job runs at 03:00 UTC.

## Not Covered

- Coverage registration, pending corrections and falsifications: `compare_sources` accepts them, and
  the job passes none.
- A rule change that changes a winner blocks the day until a person publishes it with a named release;
  the scheduled job has no way to pass one.
- A key that both vendors deleted keeps blocking its day, because a verdict cannot say that a key has no
  value.
- A correction whose idempotency key is used again under another day is not noticed: each day is
  compared alone.
- Blocked compares are reported by the failed step and not stored.

## Proof

```bash
uv run --frozen python -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. \
  tests/unit/examples/test_daily_compare_pipelines.py
```

The acceptance in `tests/integration/examples/test_daily_compare_job.py` runs the job, also through
Dagster, against a real catalog when `DI_EFFECT_DUCKLAKE_CATALOG` and `DI_EFFECT_DUCKLAKE_DATA` are
set, and needs the `duckdb` and `pyarrow` extras of the test environment.
