# Delta for Document Lifecycle

---

## MODIFIED Requirements

### Requirement: Planning Archive Uses Registered Series Directories

Planning archive evidence MUST group historical packet families under registered series directories
below `docs/planning/archive/` while preserving registered series filenames inside each family.

#### Scenario: archived planning packet filenames encode series and ordinal

- GIVEN a retained historical planning document belongs to a known planning packet family
- WHEN document naming and DocOS registry synchronization evaluate that file
- THEN the path MUST use the `docs/planning/archive/<series-directory>/<series-ordinal-slug>.md`
  shape
- AND the series directory MUST identify the historical planning packet family
- AND the filename MUST retain the registered `series-ordinal-slug.md` identity
- AND direct flat files MUST NOT remain under `docs/planning/archive/`

#### Scenario: historical planning archive renames preserve identity through redirects

- GIVEN a historical planning archive document path is moved into a registered series directory
- WHEN DocOS registry and semantic-link normalization process the current docs tree
- THEN the old path MUST be represented through `docs/_meta/redirects.toml` when compatibility is
  required
- AND generated registry, catalog, fact ledger, toctree, and semantic links MUST point to the
  canonical nested path
