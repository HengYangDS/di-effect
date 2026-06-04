## MODIFIED Requirements

### Requirement: DocOS Registry Materialization Is Clock-Stable

DocOS registry materialization MUST keep generated registry outputs deterministic across
wall-clock-only changes, and MUST update generated freshness dates only when the registry content
itself changes.

#### Scenario: full DocOS registry projections stay synchronized before publication

- GIVEN tracked documentation changes add, remove, rename, or resize governed document entries
- WHEN full policy validates DocOS control artifacts before protected branch publication
- THEN `docs/_meta/registry.toml` MUST match the output of `di-effect docs sync registry`
- AND `docs/operations/registry-guide.md` MUST match the regenerated registry guide
- AND `docs/_meta/catalog.json` MUST match the output of `di-effect docs artifacts control`
- AND `docs/_generated/all_docs.rst` MUST match the output of `di-effect docs toctree`
- AND protected branch publication MUST fail until those tracked DocOS projections are synchronized
