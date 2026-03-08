# 2026-03-03 DocOS v2 Rollout

## Date

2026-03-03

---

## Summary

**From Applied Defaults:**



- Batch range: batch-00 -> batch-06
- Contracts check: warn-only
- Uniqueness check: warn-only
- Cleanup enabled: true


**From Artifacts:**



- var/reports/docos/


**From Rebalance Optimizations:**



- Adaptive merge heuristics: `min_lines + min_chars + max_merge_headings`
- Sharded-directory detection to avoid false positives on intentional split docs
- Parent-aggregate detection to avoid flagging extracted section leaf files
- Rebalance policy source: `.config/tooling/docs/rebalance.toml`
- Rebalance findings reduced from `498` to `0`

---

## Impacted Modules

- None.

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- None.

---

## Migration Notes

- None.
