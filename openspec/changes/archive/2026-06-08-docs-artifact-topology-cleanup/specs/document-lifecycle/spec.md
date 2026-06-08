# Delta for document-lifecycle

---

## ADDED Requirements

### Requirement: Docs Artifact Topology Keeps One Runtime Owner

Docs site builds MUST keep authored docs, tracked generated docs views, and runtime docs artifacts
physically distinct.

#### Scenario: default docs build removes stale runtime pages

- GIVEN `di-effect docs build` writes to a path under `var/artifacts/docs/`
- AND that output directory contains files from a document that no longer exists under `docs/`
- WHEN the docs build runs
- THEN the output directory MUST be cleaned before Sphinx materializes the site
- AND the removed document MUST NOT survive in `var/artifacts/docs/html/`

#### Scenario: docs source tree does not contain output roots or empty config shells

- GIVEN local or tracked paths named `docs/_build`, `docs/_static`, or `docs/_templates` exist
  without explicit content authority
- WHEN artifact hygiene validates repository residue
- THEN those paths MUST be reported as docs artifact topology residue
- AND tracked `.gitkeep` or equivalent placeholders MUST NOT be used to preserve empty docs
  directories

#### Scenario: tracked generated views remain distinct from runtime copies

- GIVEN `docs/_generated` contains tracked generated documentation views
- AND Sphinx emits copied/generated site files under `var/artifacts/docs/html/`
- WHEN docs build or docs artifact checks evaluate those paths
- THEN `docs/_generated` MUST remain the reviewable generated-view surface
- AND `var/artifacts/docs/html/` MUST remain untracked runtime output refreshed by clean builds
