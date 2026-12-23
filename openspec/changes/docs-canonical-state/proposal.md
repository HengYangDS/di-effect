# Proposal: Canonical State In The Document Metadata

## Why

ETHOS 0.2.0's paradigm check reports 65 tracked documents under `docs/` whose front matter
`state` is a departed value: `active` on 47 pages, `experimental` on 17 and `planned` on 1.
`canonical` is the accepted state for a document that is part of the repository's settled
documentation. The owner approved changing those state lines in a small lane.

## What Changes

- The front matter `state` line of 62 of those pages becomes `state: canonical`: 45 pages from
  `active` and 17 from `experimental`. The lines are written by ordinary edit from the plan
  `ethos lane repair-paradigm` previews, after path prewrite admission.
- The page bodies are not rewritten.

The product's `repair-paradigm --apply` refuses the whole plan on its patch admission
(`product_reference_not_admitted_at_baseline:import:pip`): three release-notes pages that the
plan also lists name `pip` in their bodies, and `pip` is not declared at the baseline. Those
three pages (`docs/reference/release/release-notes-v0.3.1.md`, `v0.4.0.md`, `v0.5.0.md`) are out
of scope until the owner decides.

Out of scope: the three release-notes pages; the 376 findings the same preview reports only,
364 of them `package-docstring`, 8 `document-metadata-keys` and 4 `positive-contract`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. A metadata value changes; no requirement changes.

## Impact

- 62 Markdown files under `docs/`, one front matter line each.
