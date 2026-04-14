---
Status: stable
Date: 2026-04-14
---

# Streaming Templates: Quality Validation

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-08.04 Data Quality Validation Templates

```text
// Null checks
select count(*) as null_ts from tick where isNull(ts)

// Dedup checks
select sym, ts, count(*) as c from tick group by sym, ts having c > 1

// Key consistency
select sym from trade where sym not in (select sym from instrument)
```

### DDB-08.04.01 Quality checklist (template)

| Check          | Description                         | Failure handling  |
| -------------- | ----------------------------------- | ----------------- |
| schema/version | field consistency and version match | block publish     |
| row_count      | row count drift in key tables       | quarantine        |
| null_ratio     | null ratio in critical fields       | alert or block    |
| key_uniqueness | primary/composite key uniqueness    | block publish     |
| time_order     | time series monotonicity            | trigger replay    |
| pit_gap        | PIT gap check                       | freeze + backfill |

Notes:

- Gold datasets run strict mode; Silver/Bronze can degrade to alerts.
- Results should sync to data map health snapshots.