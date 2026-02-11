# 02 Access and Standards: Quality Gates

## 2.3 Quality Gate Thresholds (By Data Type)

| Type | Key check | Suggested threshold | Failure action |
| --- | --- | --- | --- |
| tick/snapshot | dedup ratio | <= 0.5% | block publish |
| tick/snapshot | out-of-order | <= 0.1% | trigger replay |
| minute | gap ratio | <= 0.2% | patch backfill |
| daily | row drift | <= 2% | quarantine |
| fundamentals | critical nulls | <= 0.5% | block publish |
| news | dedup ratio | <= 2% | degrade to alert |

Notes:

- Thresholds should be refined by asset class and venue.
- Gold datasets block on violations; Silver/Bronze can degrade.
