# 09 Ops Foundation: Patch and Backfill

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-09.03 Patch and Backfill

- Real-time outputs feed L1; delayed or out-of-order records go to patch tables.
- Merge patch tables with base tables via a view for downstream use.
- Replay historical windows to recompute metrics and factors.
- Ensure replay aligns with streaming logic for consistency.
