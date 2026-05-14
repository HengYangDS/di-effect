# Design: Rename architecture planning boundary

---

## Context

The architecture corpus is now flat and derived. It contains a boundary document that tells readers
where delivery plans belong, but the old `implementation-roadmap.md` path preserved the exact
concept the document was trying to keep out of architecture. The sync helper also carried that
filename as a counted architecture document, which would keep regenerating the old label if the
tooling surface were used later.

---

## Decisions

- Use `planning-boundary.md` as the stable document identity.
- Keep the document in `docs/architecture` because the boundary itself is architecture governance.
- Update all tracked internal links instead of adding a redirect or successor map.
- Remove stale `docs/_meta/redirects.toml` rows for deleted `core/00` through `core/06` section
  trees because their targets do not exist and the repo does not preserve those removed architecture
  paths.
- Update the design-doc count synchronization helper and focused test so future generated count
  updates do not reintroduce the old roadmap label.

---

## Validation

- `./di-effect docs check fast docs/architecture`
- `./di-effect docs check governance registry-validation`
- `./di-effect docs check governance registry-completeness`
- `./di-effect docs check governance registry-orphans`
- `./di-effect docs check governance machine-doc-schema`
- `./di-effect docs toctree --check`
- `./di-effect repo openspec official validate --specs`
- `./di-effect repo openspec official validate --changes`
- `./di-effect repo openspec check change-completeness`
- `./di-effect repo openspec check spec-deltas`
- `./di-effect test run --no-coverage --no-report --
  tests/unit/di_effect_tooling/repo/docs/governance/sync/test_design_doc_counts.py -q -o addopts=''`
