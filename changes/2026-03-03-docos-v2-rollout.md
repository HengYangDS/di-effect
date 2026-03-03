# 2026-03-03 DocOS v2 Rollout

- Status: Active
- Scope: Global documentation governance foundation
- Mode: Non-interactive batch rollout
- Notes: Control plane + scaffold + quality gates + cleanup reports

## Applied Defaults

- Batch range: batch-00 -> batch-06
- Contracts check: warn-only
- Uniqueness check: warn-only
- Cleanup enabled: true

---

## Artifacts

- var/reports/docos/

---

## Rebalance Optimizations

- Adaptive merge heuristics: `min_lines + min_chars + max_merge_headings`
- Sharded-directory detection to avoid false positives on intentional split docs
- Parent-aggregate detection to avoid flagging extracted section leaf files
- Rebalance policy source: `.config/tooling/docs/rebalance.toml`
- Rebalance findings reduced from `498` to `0`
