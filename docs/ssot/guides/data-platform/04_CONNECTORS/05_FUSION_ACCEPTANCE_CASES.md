# Data Platform - Fusion Acceptance Use Cases (Minimal)

- **Index**: [../README.md](../README.md)
- **Section Index**: [README.md](README.md)
- **Back**: [../../README.md](../../README.md)
- **Spec/Plan/Runner**: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-02-08
- **Reference map**: [../00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## Contents

- [Purpose](#purpose)
- [Case 1: RDBMS Primary + S3 Backup](#case-1-rdbms-primary--s3-backup)
- [Case 2: Dual Vendor Feeds](#case-2-dual-vendor-feeds)
- [Quick Evidence Bundle (Minimal)](#quick-evidence-bundle-minimal)

______________________________________________________________________

## Purpose

> **Goal**: Provide minimal acceptance cases for multi-source fusion.

Use when:

- Primary + backup sources are fused.
- You need evidence for acceptance gates.

______________________________________________________________________

## Case 1: RDBMS Primary + S3 Backup

Scenario:

- Primary: RDBMS extract (`orders_a`)
- Backup: S3 snapshot (`orders_b`)
- Merge: deterministic key + timestamp

Acceptance checks:

| Check         | Evidence                                    | Pass criteria               |
| ------------- | ------------------------------------------- | --------------------------- |
| Row count     | counts by partition                         | within `obs.volume.min/max` |
| Checksum      | hash diff by partition                      | within tolerance            |
| Freshness     | `data.freshness.s` vs `obs.freshness_sla_s` | within SLA                  |
| Degrade trace | audit event + `source.degraded`             | recorded                    |

Sample diff SQL (portable):

```text
-- counts by partition
select
  ds,
  count(*) as cnt_a
from {{dataset('orders_a')}}
group by ds;

select
  ds,
  count(*) as cnt_b
from {{dataset('orders_b')}}
group by ds;
```

Checksum example (portable):

```text
-- checksum by partition (example hash)
select
  ds,
  md5(string_agg(cast(order_id as varchar), ',' order by order_id)) as checksum_a
from {{dataset('orders_a')}}
group by ds;
```

Notes:

- Use the same merge key and timestamp as in `source.params`.
- Store diff outputs in audit sink.

______________________________________________________________________

## Case 2: Dual Vendor Feeds

Scenario:

- Source A: vendor feed (`orders_vendor_a`)
- Source B: vendor feed (`orders_vendor_b`)
- Normalize to a common schema before merge.

Acceptance checks:

| Check             | Evidence                       | Pass criteria     |
| ----------------- | ------------------------------ | ----------------- |
| Schema alignment  | schema registry or schema diff | compatible        |
| Key uniqueness    | dedup sample report            | no duplicate keys |
| Merge determinism | repeat merge result checksum   | stable            |

Minimal normalization step:

```text
-- normalize_vendor.sql
select
  order_id,
  updated_at,
  amount,
  'vendor_a' as source_id
from {{dataset('orders_vendor_a')}}
```

Notes:

- Normalize before merge if source schemas differ.
- Enforce `backfill.dedup_key` on the merge step.

______________________________________________________________________

## Quick Evidence Bundle (Minimal)

- Partition counts (A vs B)
- Partition checksum (A vs B)
- `quality.pass` report
- `source.failover` or `source.degraded` audit event (if applicable)
