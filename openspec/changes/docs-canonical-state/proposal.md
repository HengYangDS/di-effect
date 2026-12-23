# Proposal: Canonical State In The Document Metadata

## Why

ETHOS 0.2.0's paradigm check reports 65 tracked documents under `docs/` whose front matter
`state` is a departed value: `active` on 47 pages, `experimental` on 17 and `planned` on 1.
`canonical` is the accepted state for a document that is part of the repository's settled
documentation. The owner approved changing those state lines.

## What Changes

- The front matter `state` line of all 65 pages becomes `state: canonical`.
- The page bodies are not rewritten, and no tool reference is declared.

The product's `repair-paradigm --apply` refuses the whole plan on its patch admission
(`product_reference_not_admitted_at_baseline:import:pip`): three release-notes pages name `pip`
in their bodies, and the admission requires a changed file's references to be declared at the
baseline; this repository does not declare `pip`. That admission is intended design, not a
defect. The owner chose ordinary edit for those three pages as well, without adding a
declaration.

Out of scope: the 376 findings the same preview reports only, 364 of them `package-docstring`,
8 `document-metadata-keys` and 4 `positive-contract`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. A metadata value changes; no requirement changes.

## Impact

- 65 Markdown files under `docs/`, one front matter line each.
