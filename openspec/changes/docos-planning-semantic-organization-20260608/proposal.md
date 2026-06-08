# Proposal: docos-planning-semantic-organization-20260608

## Summary

Move current operational planning surfaces out of `docs/planning/`, leave planning as a governed
historical sediment index, and record the move through existing DocOS registry relation metadata.

---

## Why

As of 2026-06-08, `docs/planning/` mixes live execution contracts, transitional indexes, and
historical planning packets. That makes readers inspect prose to know whether a page can guide
action. The DocOS model already has the right axes: Subject, Role, State, and Relation. The
repository should use those fields instead of preserving a second planning-specific authority layer.

---

## What Changes

- Move active continuity and closeout documents to `docs/operations/`.
- Move the active tooling replacement matrix to `docs/guides/reference/`.
- Collapse historical ecosystem planning archive files into `docs/planning/archive/`.
- Update planning navigation so it routes to current owning domains first and exposes archive
  material as evidence only.
- Update registry metadata, redirects, and generated DocOS artifacts for the new physical layout.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-planning-semantic-organization; reuse=extend; change=active
  planning records must live in their owning knowledge domain while `docs/planning/` retains
  historical planning evidence and transition routing; facet:lifecycle=archive;
  facet:surface=docs,schema; facet:authority=repo-local

---

## Non-Goals

- Rewriting historical archive content.
- Adding a new planning metadata system.
- Making `docs/planning/` a second roadmap queue.
