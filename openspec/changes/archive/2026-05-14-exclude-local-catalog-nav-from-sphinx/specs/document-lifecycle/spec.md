# Delta for document-lifecycle

---

## ADDED Requirements

### Requirement: Sphinx Excludes Local-Only Catalog Navigation Artifacts

Sphinx documentation builds MUST exclude local-only generated catalog navigation artifacts that are
ignored by git and not part of the tracked docs toctree.

#### Scenario: stale local catalog nav does not create docs warnings

- GIVEN `docs/_generated/catalog_nav.rst` exists as an ignored local generated artifact
- AND the file contains stale references to retired documents
- WHEN Sphinx docs build or linkcheck runs with the tracked docs configuration
- THEN Sphinx MUST exclude `_generated/catalog_nav.rst` from source scanning
- AND the stale local artifact MUST NOT produce repository documentation warnings
