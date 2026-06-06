# Design: docos-subject-authority-metadata-20260606

## Decision

Keep `docs/_meta/registry.toml` as the only authored authority for DocOS subject relation metadata.
The implementation adds a single registry-field contract in the existing registry model module and
reuses it from sync, render, catalog, and manifest code paths.

## Rationale

The relation graph is document metadata, not a new artifact class. Adding a separate index would
split authority and make generated views look canonical. Keeping optional relation fields on the
registry row preserves SSOT, keeps the graph MECE at the subject/scope level, and lets generated
artifacts remain projections.

## Boundaries

- Sync preserves non-empty optional relation fields from existing registry rows.
- TOML rendering emits optional relation fields only when present and non-empty.
- Catalog and manifest projection copy registry fields for discovery only.
- The pilot metadata covers only the DocOS design, operating model, and portal view.

## Alternatives Rejected

- New `docs/_meta/relations.toml`: rejected because it would create a second authority for document
  relation truth.
- Mass registry migration: rejected because the immediate need is to make the relation contract
  durable before broader classification.
