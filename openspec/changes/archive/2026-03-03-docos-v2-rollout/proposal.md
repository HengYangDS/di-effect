---
id: CHG-20260303-docos-v2-rollout
status: accepted
owner: unassigned
date: 2026-03-03
summary: Applied default DocOS v2 rollout settings.
links:
  spec:
  decision:
ssot_refs: []
---

# 2026-03-03 DocOS v2 Rollout

---

## Summary

**From Applied Defaults:**

- Batch range: batch-00 -> batch-06
- Contracts check: warn-only
- Uniqueness check: warn-only
- Cleanup enabled: true

**From Artifacts:**

- [var/reports/docos/](../../../../var/reports/docos)

**From Rebalance Optimizations:**

- Adaptive merge heuristics: `min_lines + min_chars + max_merge_headings`
- Sharded-directory detection to avoid false positives on intentional split docs
- Parent-aggregate detection to avoid flagging extracted section leaf files
- Rebalance policy source: `.config/tooling/docs/rebalance.toml`
- Rebalance findings reduced from `498` to `0`

---

## Why

- Rationale is captured in Summary and Spec Delta.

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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
