# Design: Examples Doc Boundary Compression

## Decision

Separate the examples documentation roles:

- `README.md` owns the top-level boundary and proof summary.
- `index.md` hosts lookup projections generated from the executable catalog.
- `catalog-governance.md` owns durable maintenance rules.
- `example_catalog.py` remains the owner of public path, proof-kind, workflow-lane, and notebook
  authority facts.

## Rationale

The repository already has generated catalog projections. Keeping parallel hand-written tables makes
docs look current only until the next catalog edit. Compressing those tables out of handwritten docs
follows the Tao rule that derived views are disposable and local owner truth stays local.

## Reuse Decision

Reuse the existing examples catalog, docs projection helpers, and integration tests. Extend tests to
reject duplicate public paths outside generated blocks instead of adding a second docs inventory
scanner.

## Boundaries

- Handwritten docs may explain boundaries and commands.
- Handwritten docs must not copy public entrypoint inventories.
- Generated docs blocks remain refreshed through `di-effect docs auto-blocks`.
