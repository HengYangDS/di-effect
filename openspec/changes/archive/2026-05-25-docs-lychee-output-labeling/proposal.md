# Proposal: Docs Lychee Output Labeling

---

## Status

- State: active
- Owner: proof-lane-execution
- Created: 2026-05-25

---

## Summary

Make documentation link-probe output distinguish external-link and local-anchor lychee checks.

---

## Why

`di-effect docs check fast` runs two lychee probes after Vale: one for external links and one for
local anchors. Both probes currently stream lychee's compact summary directly, so successful runs
can show two identical-looking lines under `Vale prose passed.` without saying which probe produced
each line.

That weakens gate diagnosis. Operators should not infer proof-lane meaning from raw third-party tool
output ordering.

---

## What Changes

- Route lychee checks through a repo-owned docs content command that emits a probe-specific summary.
- Keep lychee as the underlying checker.
- Split probe schemes so external-link checks cover `http`, `https`, and `mailto`, while
  local-anchor checks cover `file` links with fragments.
- Flush step labels before subprocess output so proof-lane labels appear before command output.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=documentation-proof-output; reuse=extend; change=lychee link
  probes emit labeled summaries instead of duplicate unlabeled compact output; facet:surface=docs

---

## Non-Goals

- No new documentation quality tool.
- No change to Vale prose lint rules.
- No new skill.
- No broad rewrite of docs-check step scheduling.
