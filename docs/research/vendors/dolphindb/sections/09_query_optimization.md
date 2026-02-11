# 09 Ops Foundation: Query Optimization

## 9.5 Key Query Optimization

- Always include partition keys (e.g., `date`, `sym`) to enable pruning.
- Use `aj` for trade/quote alignment.
- Use moving window functions for rolling metrics.
