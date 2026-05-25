# Design: Docs Lychee Output Labeling

---

## Problem

The fast docs lane already has distinct step labels:

- `Check external links (lychee)`
- `Check local anchors (lychee)`

The visible output remains ambiguous because the subprocess output is lychee's compact summary for
both probes. The labels are also emitted through unflushed fallback `print`, while subprocess output
is flushed line-by-line, so raw tool output can appear before step labels.

---

## Decision

Use a repo-owned content command for lychee execution:

`di-effect docs check content link-probe --probe <external-links|local-anchors> ...`

The command runs lychee with JSON output, then emits one labeled repo summary:

- `Lychee external links passed: ...`
- `Lychee local anchors passed: ...`

The command preserves lychee diagnostics on failure by printing parsed error maps or raw output when
JSON parsing fails.

---

## Probe Semantics

- `external-links`: checks `http`, `https`, and `mailto` schemes.
- `local-anchors`: checks `file` scheme and includes fragments.

This makes the two probes physically and semantically distinct instead of relying on two runs of the
same compact output mode.

---

## Alternatives Rejected

- Add more prose around the existing command output: this keeps third-party output as the diagnostic
  surface.
- Disable one lychee probe: this reduces coverage rather than clarifying it.
- Add shell wrappers: this would add a noncanonical command surface.
