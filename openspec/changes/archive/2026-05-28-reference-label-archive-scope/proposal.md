# Proposal: Reference Label Archive Scope

## Why

The semantic reference-label check introduced by the previous change correctly blocks generic
`[source]` link labels in live documentation surfaces, but full policy also scans historical archive
documents under `docs/**/archive/`.

Archived records are evidence of prior state. Rewriting them only to satisfy a new prose convention
would blur historical truth and contradict the change's non-goal. The check must therefore skip
archive paths by construction.

## What Changes

- Skip paths containing an `archive` segment in the reference-label validator.
- Add a focused regression test for archive-path exclusion.
- Record the exclusion in the document-lifecycle spec.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=semantic-reference-text; reuse=extend; change=reference-label
  validation excludes archive paths so historical records remain immutable; facet:surface=docs;
  facet:lifecycle=validation

## Non-Goals

- No rewrite of archived records.
- No relaxation for live docs, rules, config, tooling docs, or active OpenSpec changes.
