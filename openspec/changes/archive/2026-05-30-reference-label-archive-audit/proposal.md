# Proposal: reference-label-archive-audit

## Why

The live documentation and rules surfaces already reject generic visible link labels such as
`source`, but archived project documents still contain a small number of those labels. The default
skip for archives is correct because archived records are historical evidence, yet maintainers need
an explicit way to audit or repair archived docs when style work intentionally touches them.

Without an opt-in archive mode, the rule is asymmetric: the style guide says semantic labels are the
uniform paradigm, while the checker cannot be pointed at archive paths to verify a targeted archive
cleanup.

## What Changes

- Add `--include-archive` to `di-effect docs check content reference-labels`.
- Keep the default scan behavior unchanged: live governed Markdown is blocking, archived records are
  skipped.
- Include `include_archive` in Markdown reference-label cache fingerprints.
- Replace the remaining generic `([source][ref-*])` labels in docs/dec and docs/planning archive
  records with semantic target labels.
- Clarify the documentation style guide so archives are skipped by default but auditable by explicit
  opt-in.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=semantic-reference-text; reuse=extend; change=reference-label
  validation keeps archive skips as the default while supporting explicit archive audits; primary
  invariant=visible Markdown link text must identify target role or identity when the audited scope
  includes that record; reason=archive cleanup work needs the same semantic label checker without
  converting historical archives into default blocking debt; facet:surface=docs;
  facet:lifecycle=validation

## Non-Goals

- No rewrite of OpenSpec historical archive records.
- No change to default docs fast or full-policy archive skip behavior.
- No new lint engine or separate link-style policy store.

## Impact

- Maintainers can run targeted archive link-label cleanup with:
  `di-effect docs check content reference-labels --include-archive <paths>`.
- Live docs/rules behavior remains unchanged.
