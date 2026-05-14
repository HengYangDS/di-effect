# Design: Refine Architecture Navigation Order

---

## Context

The DocOS catalog already carries two relevant inputs:

- registry entries with document paths and zones;
- collection entries with reader-oriented paths.

The catalog navigation renderer grouped entries by zone and then sorted by path. That kept output
deterministic, but ignored the collection path that humans and agents use for architecture reading.

---

## Decisions

- Keep zone grouping unchanged. The navigation remains a catalog-zone view, not a collection-only
  view.
- Build a collection-order index from `catalog["collections"][*]["entries"]`.
- Normalize collection entries by removing a leading `docs/` prefix and dropping fragment anchors
  before matching catalog-relative document paths.
- Sort documents inside each zone by collection order first, then by path for deterministic
  fallback.
- Keep the architecture corpus as derived prose with explicit authority traces rather than making it
  a new source of truth.

---

## Alternatives

- Reordering registry rows alone was rejected because the renderer sorted by path inside each zone.
- Hard-coding architecture paths in the renderer was rejected because collections are the existing
  reader-order metadata surface.
- Adding redirects or deletion maps was rejected because the repository has not published these
  paths externally and the current architecture corpus should not preserve old-path narratives.

---

## Validation

- Unit coverage verifies collection-ordered output within an architecture zone.
- Architecture docs checks verify formatting, links, prose, Mermaid absence, registry sync, and
  artifact sync.
- OpenSpec validation covers the behavior delta.
