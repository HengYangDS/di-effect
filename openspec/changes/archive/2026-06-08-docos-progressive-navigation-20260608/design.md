# Design: docos-progressive-navigation-20260608

## Model

Navigation is a view over authority, not authority itself. The reader path should answer four
questions in order:

1. Who are you in this moment?
1. What are you trying to do?
1. Which surface owns the fact or transition?
1. Which deeper index is worth opening only after the owner is known?

This preserves low cognitive load without hiding the full knowledge base.

## Physical Scope

Use existing surfaces only:

- `docs/README.md` remains the primary Markdown entry.
- `docs/index.rst` remains the Sphinx entry.
- `docs/portal/README.md` remains the reader-task portal.
- `docs/zones/README.md` remains the zone map.
- `docs/_meta/collections.toml` remains the collection control object.

No new navigation directory or duplicated table source is introduced.

## Registry Semantics

Portal and zone pages are derived views. They should be active and renderable, but they should not
claim source authority. Their truth comes from DocOS design, the documentation operating model, and
the registered owner documents they link to.
