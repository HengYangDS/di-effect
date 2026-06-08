# Proposal: docos-fact-ledger-20260608

## Summary

Add a generated DocOS fact ledger so documentation cleanup phases in this execution batch can
classify and move documents from a single machine-readable evidence base.

---

## Why

The documentation system now has registry-owned authority metadata, but cleanup still needs a
repeatable fact base before any broad movement or archival work. Human review alone can mix stale
plans, active authority, generated views, and historical evidence. A generated ledger lets the
cleanup sequence reason from registry truth without creating a second source of authority.

---

## What Changes

- Generate `docs/_meta/fact_ledger.json` from `docs/_meta/registry.toml`.
- Include document existence, core registry fields, subject metadata, path-like relation edges, and
  issue candidates.
- Add the fact ledger to the artifact control command and check mode.
- Register the new generated artifact as a stable machine-consumed path.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-fact-ledger; reuse=extend; change=DocOS artifact generation
  publishes a registry-derived fact ledger for documentation cleanup and governance review without
  turning the ledger into a second authority; facet:lifecycle=implementation,validation;
  facet:surface=docs,schema; facet:authority=derived

---

## Non-Goals

- Moving, archiving, or rewriting documents in this phase.
- Making the fact ledger authoritative over the registry.
- Enforcing relation integrity; this phase only exposes issue candidates.
