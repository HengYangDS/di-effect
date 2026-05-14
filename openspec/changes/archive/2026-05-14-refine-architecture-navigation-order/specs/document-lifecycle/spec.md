# Delta for document-lifecycle

---

## ADDED Requirements

### Requirement: Catalog Navigation Preserves Collection Reading Order

DocOS catalog navigation generation MUST honor collection-defined reading order for documents that
belong to a collection, while keeping deterministic fallback ordering for documents outside any
collection reading path.

#### Scenario: collection entries order zone navigation

- GIVEN `docs/_meta/catalog.json` contains existing catalog entries and collection entries
- WHEN `di-effect docs artifacts toctree` generates the catalog navigation
- THEN documents listed in a collection MUST appear in that collection order within their catalog
  zone
- AND collection entry paths with a leading `docs/` prefix MUST match catalog-relative paths
- AND collection entry fragment anchors MUST NOT prevent matching the underlying document
- AND catalog documents not listed in a collection MUST remain sorted by path after
  collection-ordered documents in the same zone
