# Design: Exclude Local Catalog Nav From Sphinx

---

## Context

`docs/_generated/catalog_nav.rst` is a local generated artifact and is ignored by git. It is not part
of the tracked Sphinx navigation in `docs/index.rst`, but Sphinx still scans any source file present
under `docs/` unless it is excluded.

When a stale local copy remains, Sphinx reports toctree warnings for retired document paths even
though the tracked catalog and docs registry are current. This makes docs warning status depend on
ignored local residue.

## Approach

Exclude `_generated/catalog_nav.rst` in `docs/conf.py` so Sphinx builds and linkcheck ignore the
local-only catalog navigation artifact. Keep tracked generated docs and `docs/_generated/all_docs.rst`
inside Sphinx scope.

Add a focused config test that asserts the local catalog nav artifact stays excluded.

## Tradeoffs

- This does not relax checks for tracked generated documentation.
- Operators can still generate `catalog_nav.rst` explicitly with `di-effect docs artifacts toctree`;
  it simply no longer affects Sphinx warning counts when left behind locally.
