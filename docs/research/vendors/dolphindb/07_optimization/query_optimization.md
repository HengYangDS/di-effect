# 09 Ops Foundation: Query Optimization

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-09.05 Key Query Optimization

- Always include partition keys (e.g., `date`, `sym`) to enable pruning.
- Use `aj` for trade/quote alignment.
- Use moving window functions for rolling metrics.
