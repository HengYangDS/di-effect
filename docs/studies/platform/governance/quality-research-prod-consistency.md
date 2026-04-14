---
Status: stable
Date: 2026-04-14
---

# Access and Standards: Research vs Production Consistency

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-02.04 Research vs Production Consistency Check

Steps:

1. Freeze `schema.name/version` and `as_of_time`.
1. Run key DAGs in research and production.
1. Compare `row_count`, `checksum`, and quantiles.
1. Sample diff details and record root cause.

Suggested gates:

- Use the reconciliation thresholds per GOV-07.02 in
  [`compliance-reconciliation.md`](compliance-reconciliation.md) for row, checksum, and quantile
  diffs.
- Record any deviation and root cause in the evidence pack.