# Delta for document-lifecycle

______________________________________________________________________

## ADDED Requirements

### Requirement: DocOS And RepoOS Stay Separate

The repository MUST keep `docs/_meta/` as the documentation-domain control plane and MUST place repo-wide ontology and control inputs under `.config/tooling/repo/meta/` so documentation governance does not become the whole-repo meta plane.

#### Scenario: Docs governance stays local to the docs domain

- GIVEN a governed document under `docs/`
- WHEN DocOS classifies, validates, or catalogs that document
- THEN `docs/_meta/` MUST remain the authoritative docs-domain control plane
- AND non-document repo assets MUST NOT be forced into `docs/_meta/` as their canonical metadata source

#### Scenario: Repo-wide ontology governs non-doc surfaces

- GIVEN a package, proof surface, tool shell, or resource pack outside `docs/`
- WHEN automation needs canonical repo-wide ontology metadata
- THEN it MUST resolve that metadata from `.config/tooling/repo/meta/` or its compiled views
- AND DocOS MAY consume that metadata only as a downstream projection where needed
