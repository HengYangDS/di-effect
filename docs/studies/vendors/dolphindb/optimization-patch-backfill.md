---
Status: stable
Date: 2026-04-14
---

# Ops Foundation: Patch and Backfill

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-09.03 Patch and Backfill

- Real-time outputs feed L1; delayed or out-of-order records go to patch tables.
- Merge patch tables with base tables via a view for downstream use.
- Replay historical windows to recompute metrics and factors.
- Ensure replay aligns with streaming logic for consistency.