---
Status: stable
Date: 2026-04-14
---

# Access and Standards: Quality Gates

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-02.03 Quality Gate Thresholds (By Data Type)

| Type          | Key check      | Threshold source                  | Failure action   |
| ------------- | -------------- | --------------------------------- | ---------------- |
| tick/snapshot | dedup ratio    | SSOT Default Thresholds (Minimal) | block publish    |
| tick/snapshot | out-of-order   | SSOT Default Thresholds (Minimal) | trigger replay   |
| minute        | gap ratio      | SSOT Default Thresholds (Minimal) | patch backfill   |
| daily         | row drift      | SSOT Default Thresholds (Minimal) | quarantine       |
| fundamentals  | critical nulls | SSOT Default Thresholds (Minimal) | block publish    |
| news          | dedup ratio    | SSOT Default Thresholds (Minimal) | degrade to alert |

Notes:

- Thresholds are defined in SSOT Default Thresholds (Minimal):
  [`../../../guides/data-platform/appendix.md`][ref-1].
- Thresholds should be refined by asset class and venue.
- Gold datasets block on violations; Silver/Bronze can degrade.
- Use SSOT Default Thresholds (Minimal) as the canonical quality gate list; this table is an index.

[ref-1]: ../../../guides/data-platform/appendix.md
