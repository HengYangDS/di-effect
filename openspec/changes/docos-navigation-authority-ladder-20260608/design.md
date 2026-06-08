# Design: docos-navigation-authority-ladder-20260608

## Decision

Keep root, portal, and zones as derived navigation surfaces, but make each one expose the same
authority ladder:

1. Tao and live contracts for source judgment.
1. OpenSpec, ADR, and DEC for current authority.
1. Guides, operations, packages, and skills for accepted use.
1. Studies, planning, closeout, and reports for evidence.
1. Portal, zones, catalog, and manifest for derived views.

## Rationale

This preserves discoverability without moving files or adding a new information architecture entity.
The root page gives shortest paths, the portal gives reader-task routing, and zones explain physical
boundaries. All three now route back to authority instead of treating the page itself as authority.

## Boundaries

- Navigation pages remain derived views.
- Registry and fact ledger remain the control-plane source for document identity and relations.
- Planning and studies remain evidence unless promoted through an owning surface.
- The verification drift repair is limited to existing surfaces: tooling core-authority declares the
  existing governance effect-substrate lane, and terminal capsule keeps behavior while importing the
  shared command-surface `--check` contract. Neither change creates a new docs-system authority.
