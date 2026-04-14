---
Status: stable
Date: 2026-04-14
---

# Ops Foundation: PIT and CDC

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-09.04 PIT/CDC Template

### DDB-09.04.01 PIT table design

- Define `as_of_date`/`snapshot_date` partition columns.
- Record version, change time, and source system.

### DDB-09.04.02 CDC and state tables

- Use PKEY for current state.
- Snapshot to OLAP for historical views.

### DDB-09.04.03 As-of query example

```sql
asof_ts = timestamp("YYYY.MM.DD HH:MM:SS")
select * from minute_pit
where asof_ts >= valid_from and asof_ts < valid_to
```

Notes:

- `valid_from/valid_to` are produced by PIT/CDC pipelines.
- When patches exist, prefer PIT views over base tables.