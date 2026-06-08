# Proposal: docos-semantic-audit-20260608

## Summary

Record a full DocOS semantic audit snapshot before navigation and governance automation work.

---

## Why

The repository needs facts before destructive docs cleanup. Current automated checks should decide
whether stale, duplicate, or relation-broken documents exist before any archive or move is proposed.
The audit belongs in a research dossier because it is evidence, not a new authority layer.

---

## What Changes

- Add a compact DocOS semantic audit dossier under `docs/studies/dossiers/`.
- Register the dossier and update the studies indexes.
- Preserve the conclusion that current automated evidence shows no immediate archive or duplicate
  cleanup candidates.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-semantic-audit; reuse=extend; change=DocOS semantic audits are
  evidence snapshots that route future cleanup without owning current authority;
  facet:lifecycle=validation; facet:surface=docs,schema; facet:authority=repo-local

---

## Non-Goals

- Archiving or moving documents.
- Making uniqueness blocking.
- Adding a generated audit report in this phase.
