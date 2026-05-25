# Proposal: Docs Step Label Flush

---

## Status

- State: active
- Owner: proof-lane-execution
- Created: 2026-05-25

---

## Summary

Make parallel proof-lane step labels use the same flushed output path as serial step labels.

---

## Why

The previous docs lychee output fix labeled each lychee summary, but `di-effect docs check fast`
still showed a second-order ordering defect: secondary parallel step labels could appear after the
subprocess output they were meant to introduce.

The root cause is not Vale or lychee. Serial labels use the repo-owned flushed emit helper, while
the partitioned parallel phase still fell back to Python's unflushed `print`.

---

## What Changes

- Use the shared flushed step emitter for partitioned parallel proof-lane steps.
- Add a focused test proving default primary and secondary labels both flush.
- Preserve the existing partitioning and command execution behavior.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=proof-step-output; reuse=extend; change=parallel proof step labels
  use the same flushed default emitter as serial labels; facet:surface=docs

---

## Non-Goals

- No new documentation quality tool.
- No change to lychee, Vale, or markdownlint semantics.
- No broad rewrite of docs-check scheduling.
