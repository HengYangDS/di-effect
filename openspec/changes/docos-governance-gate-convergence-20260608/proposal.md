# Proposal: docos-governance-gate-convergence-20260608

## Summary

Wire the existing DocOS relation-integrity check into the normal documentation gates so registry
relation truth is enforced wherever documentation cleanup and navigation changes are validated.

---

## Why

The relation-integrity CLI blocks duplicated canonical subject owners, broken derived/evidence
links, retired canonical owners, and asymmetric supersession edges. After the navigation and
planning sediment phases, that check must be part of the routine gate path rather than a manual
extra command.

---

## What Changes

- Run relation integrity during `di-effect docs check fast` whenever docs changes already trigger
  DocOS registry checks.
- Add relation integrity to the docs policy catalog next to registry validation.
- Add a pre-commit hook for registry relation integrity on registry/runtime changes.
- Refresh generated quality inventory if policy surfaces drift.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-governance-gate-convergence; reuse=extend; change=DocOS
  relation integrity participates in fast docs checks, policy docs gates, and registry pre-commit
  validation; facet:lifecycle=validation; facet:surface=docs,cli; facet:authority=repo-local

---

## Non-Goals

- Adding a second relation schema or second registry authority.
- Changing relation-integrity validation rules.
- Reclassifying documentation domains or moving documents.
