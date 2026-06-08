# Proposal: docos-navigation-authority-ladder-20260608

## Summary

Align DocOS navigation surfaces with the new authority ladder: entry pages route to owners, not to
blueprints or derived views as authority.

---

## Why

The docs root, portal, and zones pages are discoverability surfaces. After the constitutional model,
they should point readers first to the operating model, adoption contract, registry, and owner
surfaces. Blueprint and planning material remain useful evidence, but they must not be the default
authority path for maintaining the documentation system.

---

## What Changes

- Update the docs root documentation-maintainer path and fast path.
- Add an authority ladder to the portal.
- Add a zone authority ladder to the zones page.
- Repair verification-exposed governance drift: declare the already-archived governance
  effect-substrate lane in tooling core-authority policy and route the terminal capsule command
  surface through the shared `--check` CLI contract.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-navigation-authority-ladder; reuse=extend; change=derived
  navigation views route through owner authority before evidence or generated views;
  facet:lifecycle=validation; facet:surface=docs,schema; facet:authority=repo-local

---

## Non-Goals

- Moving documents.
- Changing registry identity.
- Adding a new navigation hierarchy or portal subsystem.
- Reworking policy runtime semantics beyond declaring the existing converged lane.
- Changing terminal capsule behavior beyond replacing a copied shared option declaration.
