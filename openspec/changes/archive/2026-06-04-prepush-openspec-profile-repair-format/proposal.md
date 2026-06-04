# Proposal: Pre-Push OpenSpec Profile Repair Format

---

## Why

Protected branch publication failed in the full pre-push policy because
`docs/guides/reference/openspec-profile-repair.md` was not formatted by the repository Markdown
formatter. Earlier changed-scope gates did not include that guide, so the composed publication
candidate exposed the drift first.

## What Changes

- Format `docs/guides/reference/openspec-profile-repair.md` with `di-effect docs format markdown`.
- Synchronize the runbook CLI inventory generated block after full-policy reprobe detected command
  catalog drift.
- Record the failure shape under the protected publication proof-lane contract.

## Non-Goals

- No content rewrite of the OpenSpec profile repair guide.
- No new formatter or documentation authority.
- No change to DocOS registry semantics.
- No manual editing outside generated CLI inventory rows.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=reference-guide-markdown-format-publication; reuse=extend;
  change=protected branch pre-push full policy rejects repository Markdown formatter drift in
  governed reference guides before remote mutation.
- `document-lifecycle`: subject=runbook-cli-inventory-publication-sync; reuse=extend; change=full
  policy requires the generated runbook CLI inventory block to match the current command catalog
  before protected branch publication.
