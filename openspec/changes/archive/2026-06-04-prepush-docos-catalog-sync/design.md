# Design: Pre-Push DocOS Catalog Sync

---

## Decision

Use the existing DocOS synchronization commands:

- `di-effect docs sync registry`
- `di-effect docs artifacts control`
- `di-effect docs toctree`

The generated catalog and all-docs toctree are accepted as projections of the tracked documentation
corpus.

## Rationale

The full policy failure named `docs/_meta/catalog.json` as stale. That file is generated from DocOS
control-plane inputs; hand editing would create a second authority. After archive, the new OpenSpec
archive documents also affect the tracked all-docs toctree. Regenerating both outputs from the
existing command plane keeps the projections derived and auditable.

## Validation

- Run DocOS registry sync and control artifact generation.
- Run `di-effect docs artifacts control --check`.
- Run `di-effect docs toctree --check`.
- Run docs fast, OpenSpec validation, skill checks, and fast-cached policy before archive and
  commit.
