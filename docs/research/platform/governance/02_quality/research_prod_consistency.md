# 02 Access and Standards: Research vs Production Consistency

- **Last Updated**: 2026-02-20

## GOV-02.04 Research vs Production Consistency Check

Steps:

1. Freeze `schema.name/version` and `as_of_time`.
2. Run key DAGs in research and production.
3. Compare `row_count`, `checksum`, and quantiles.
4. Sample diff details and record root cause.

Suggested gates:

- Use the reconciliation thresholds per GOV-07.02 in
  `docs/research/platform/governance/sections/07_reconciliation_pipeline.md` for row, checksum, and
  quantile diffs.
- Record any deviation and root cause in the evidence pack.
