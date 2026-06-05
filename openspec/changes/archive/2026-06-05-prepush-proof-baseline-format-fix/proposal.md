# Proposal: Pre-push Proof Baseline Format Fix

---

## Why

The pre-push full policy Markdown format gate reported `openspec/specs/proof-baseline/spec.md` as
not formatted. Running the repository formatter changed only Markdown line wrapping.

The existing `document-lifecycle` formatter contract already covers this repair path, so this change
records the closeout without adding a duplicate live requirement.

## What Changes

In scope:

- Run `di-effect docs format markdown` on the reported live OpenSpec spec file.
- Archive the repair under the existing Markdown formatter contract.

Out of scope:

- Changing proof-baseline semantics.
- Hand-editing Markdown wrapping.
- Adding a new formatter authority.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=live-proof-baseline-format-drift; reuse=extend; change=Pre-push
  Markdown format failures on live proof-baseline specs are closed through the repository formatter;
  facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local

## Impact

- `openspec/specs/proof-baseline/spec.md`
