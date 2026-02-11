# 02 Access and Standards: Research vs Production Consistency

## 2.4 Research vs Production Consistency Check

Steps:

1. Freeze `schema.name/version` and `as_of_time`.
2. Run key DAGs in research and production.
3. Compare `row_count`, `checksum`, and quantiles.
4. Sample diff details and record root cause.

Suggested gates:

- Row diff <= 0.1%.
- Checksum diff = 0.
- Key quantile diff <= 0.5%.
