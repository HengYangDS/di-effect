---
Status: stable
Date: 2026-04-14
---

# Data Products and Examples: PIT Semantics

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-01.06 PIT As-of Semantics and Reconciliation

Principles:

- `event_time` is business time; `ingest_time` is ingestion time.
- PIT uses `as_of_time` with `valid_from/valid_to` as the anchor.

Example query:

```sql
select *
from fundamental.finance_quarterly
where sym = :symbol
  and valid_from <= as_of_time
  and (valid_to > as_of_time or isNull(valid_to));
```

Reconciliation guidance:

- Align key row counts and checksums.
- Fix `as_of_time` windows after close per trading session calendar.