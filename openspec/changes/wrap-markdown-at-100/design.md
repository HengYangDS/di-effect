# Design: Wrap the Repository's Markdown at 100 Columns

## Context

- The ETHOS default settings and this repository's copy of them declare `printWidth = 100` with
  `proseWrap = "preserve"`. Prettier honours that width where it lays text out — code fences, table
  rows, list structure — and leaves a paragraph's line breaks where its author put them.
- Measured at this change's base: 204 governed Markdown files, 3,539 lines over 100 columns across
  171 of them.
- The writing standard allows the wrapping to change and never the words: copied text "may be
  wrapped anew and is never reworded here".

## Goals / Non-Goals

Goal: prose in every governed Markdown file fits 100 columns wherever a reflow can fit it.

Non-goals: the formatter's declared settings, the excluded files, and the words of any sentence.

## Decisions

**D1. Let Prettier do the reflow, once, with `--prose-wrap always --print-width 100`.** A script of
our own would have to know lists, blockquotes, tables, code fences and link definitions; Prettier
already does, and it is the same binary the proof's source-format gate runs.

**D2. Leave the declared setting at `preserve`.** It is the ETHOS default and the gate checks with
it. This sweep collects drift; it does not change the policy. A later edit may lengthen a line again,
and the next sweep collects it.

**D3. Skip what the ignore list names.** Archived Changes, `tests/snapshots/`, `skills/` and
`docs/archive/` are preserved originals, not formatting inputs.

**D4. Accept the residue.** Prettier never wraps a heading, a table row, a code line, or a URL it
cannot break, so those stay long. The change measures how many and names what they are.

## Risks / Trade-offs

- The diff is large: every rewrapped paragraph shows as changed. Its acceptance is that the words do
  not change, checked by comparing each file's whitespace-normalized token sequence before and
  after.
- A wrapped blockquote keeps its words and its depth; a reader diffing the text sees line breaks
  only.

## Verification

- Each governed file's whitespace-normalized token sequence is identical before and after.
- `prettier --check` under the declared settings passes on every governed file.
- The lines still over 100 columns are counted and their kinds named.
