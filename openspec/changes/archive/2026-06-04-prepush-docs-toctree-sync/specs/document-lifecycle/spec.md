## MODIFIED Requirements

### Requirement: Catalog Navigation Preserves Collection Reading Order

DocOS catalog navigation generation MUST honor collection-defined reading order for documents that
belong to a collection, while keeping deterministic fallback ordering for documents outside any
collection reading path.

#### Scenario: full docs toctree projection stays synchronized before publication

- GIVEN tracked documentation files change across the protected publication range
- WHEN full documentation policy validates generated toctree projections
- THEN `docs/_generated/all_docs.rst` MUST match the output of `di-effect docs toctree`
- AND protected branch publication MUST fail until that tracked generated projection is synchronized
