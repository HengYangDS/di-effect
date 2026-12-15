# Proposal: Wrap the Repository's Markdown at 100 Columns

## Why

The repository declares Prettier with `printWidth = 100` and `proseWrap = "preserve"`: Prettier lays
out to 100 columns what it lays out at all, and never rewraps prose. Handwritten paragraphs keep
whatever line breaks their author left, and 3,540 lines in 173 governed files now run past 100
columns. Measured at this Change's base, 3,129 of them are table rows, which no formatter wraps, and
365 are prose or other block text; the rest are code lines and link definitions. A reader on a
100-column pane sees the prose wrap at an arbitrary place.

## What Changes

- Every governed Markdown file is rewrapped once at 100 columns with Prettier's own prose reflow.
  Words, order, punctuation and structure do not change; only line breaks do.
- The declared formatter settings stay as they are, `proseWrap = "preserve"` among them: this is one
  pass over the drift, not a new policy.
- The files the formatter's ignore list excludes — archived Changes, `tests/snapshots/`, `skills/`
  and `docs/archive/` — are untouched.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- Markdown under `docs/`, the root, the packages, the examples and the tests. No code, setting or
  generated file changes.
