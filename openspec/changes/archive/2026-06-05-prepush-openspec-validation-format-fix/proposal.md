# Proposal: Pre-push OpenSpec Validation Format Fix

---

## Why

The pre-push full policy gate failed because `openspec/specs/openspec-validation/spec.md` was not in
the repository formatter's canonical Markdown shape.

This is a format drift repair, not a semantic OpenSpec requirement change. The existing
`document-lifecycle` contract already requires live OpenSpec spec format failures from policy jobs
to be repaired with `di-effect docs format markdown`.

## What Changes

In scope:

- Run the repository Markdown formatter on the reported live OpenSpec spec file.
- Archive the repair against the existing document-lifecycle formatter contract.

Out of scope:

- Hand-editing Markdown wrapping.
- Adding a second formatter rule.
- Changing the `openspec-validation` capability semantics.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=live-openspec-spec-format-drift; reuse=extend; change=Pre-push
  Markdown format failures on live OpenSpec specs are closed through the repository formatter;
  facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local

## Impact

- `openspec/specs/openspec-validation/spec.md`
