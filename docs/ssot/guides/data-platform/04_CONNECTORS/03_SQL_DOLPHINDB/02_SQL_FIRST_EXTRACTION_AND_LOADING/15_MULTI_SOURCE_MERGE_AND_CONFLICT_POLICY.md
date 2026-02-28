# Multi-Source Merge and Conflict Policy

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_SQL_FIRST_EXTRACTION_AND_LOADING.md](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

> **Goal**: Merge multiple sources deterministically with minimal app logic.

Reader guide: Use this for multi-source consolidation or late-arriving corrections.

| Policy          | Rule                  | Encoding                        | Notes                   |
| --------------- | --------------------- | ------------------------------- | ----------------------- |
| Source priority | prefer listed sources | `source.params.source_priority` | stable tie-breaker      |
| Latest update   | max timestamp         | `source.params.merge_ts`        | requires timestamp      |
| Dedup           | unique key            | `backfill.dedup_key`            | idempotent              |
| Quarantine      | isolate conflicts     | `quality.severity=fail`         | send to quarantine sink |

Minimal spec (merge by key + timestamp):

```yaml
steps:
  - name: merge_orders
    inputs: [ds://raw/orders_a, ds://raw/orders_b]
    outputs: [ds://curated/orders]
    metadata:
      sink.mode: merge
      backfill.dedup_key: order_id
      source.params:
        merge_key: order_id
        merge_ts: updated_at
        source_priority: [orders_a, orders_b]
```

Notes:

- Use dataset ids to keep lineage explicit.
- Conflicts should be logged and optionally quarantined.

Example (conflict resolution):

```text
orders_a: order_id=42, updated_at=2026-01-01T10:00:00Z, status=paid
orders_b: order_id=42, updated_at=2026-01-01T10:05:00Z, status=refunded
policy: merge_ts=updated_at, source_priority=[orders_a, orders_b]
result: status=refunded (latest timestamp wins)
```

Minimal merge SQL (windowed):

```sql
SELECT *
FROM (
  SELECT
    *,
    ROW_NUMBER() OVER (
      PARTITION BY order_id
      ORDER BY updated_at DESC, source_priority ASC
    ) AS rn
  FROM orders_union
) t
WHERE rn = 1;
```

DSL example (multi-source merge):

```python
from di_effect_data.pipeline.steps import pipeline, merge_step

merge_orders = pipeline("orders_merge").steps(
    merge_step(
        name="merge_orders",
        inputs=("ds://raw/orders_a", "ds://raw/orders_b"),
        outputs=("ds://curated/orders",),
        metadata={
            "sink.mode": "merge",
            "backfill.dedup_key": "order_id",
            "source.params": {
                "merge_key": "order_id",
                "merge_ts": "updated_at",
                "source_priority": ["orders_a", "orders_b"],
            },
        },
    )
)
```

Conflict handling policy:

| Conflict type      | Action        | Signal            | Notes         |
| ------------------ | ------------- | ----------------- | ------------- |
| Same key, later ts | accept latest | `merge_ts`        | default       |
| Same key, equal ts | use priority  | `source_priority` | deterministic |
| Missing key        | drop          | `quality.failed`  | log           |
| Schema mismatch    | quarantine    | `quality.failed`  | block publish |

Merge observability (minimal):

| Metric        | Signal               | Target  | Alert        |
| ------------- | -------------------- | ------- | ------------ |
| Conflict rate | `merge.conflict_pct` | < 1%    | P2 if > 5%   |
| Coverage      | `merge.coverage_pct` | >= 0.99 | P1 if < 0.95 |
| Late updates  | `merge.late_count`   | 0       | P2 if > 0    |

---
