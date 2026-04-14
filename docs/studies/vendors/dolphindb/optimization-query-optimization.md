---
Status: stable
Date: 2026-04-14
---

# Ops Foundation: Query Optimization

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-09.05 Key Query Optimization

- Always include partition keys (e.g., `date`, `sym`) to enable pruning.
- Use `aj` for trade/quote alignment.
- Use moving window functions for rolling metrics.