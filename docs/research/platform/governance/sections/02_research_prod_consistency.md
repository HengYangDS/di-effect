# 02 Access and Standards: Research vs Production Consistency

## 2.4 Research vs Production Consistency Check

Steps:

1. Freeze `schema.name/version` and `as_of_time`.
2. Run key DAGs in research and production.
3. Compare `row_count`, `checksum`, and quantiles.
4. Sample diff details and record root cause.

Suggested gates:

- Use the reconciliation thresholds in 7.2 for row, checksum, and quantile diffs.
- Record any deviation and root cause in the evidence pack.
