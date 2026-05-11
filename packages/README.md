# Packages

This directory contains tracked monorepo packages. Put importable product code here, not at the repo
root.

---

## Placement Rules

- `packages/<package>/pyproject.toml`: package-local metadata and build inputs.
- `packages/<package>/src/<module>/`: importable runtime code only.
- `packages/<package>/src/<module>/pkgdata/`: static package payload shipped with the wheel.
- `packages/<package>/README.md`: package-local overview, public entrypoints, and the canonical
  release-doc links to [`docs/operations/release/README.md`](../docs/operations/release/README.md)
  and [`docs/operations/release/CHANGELOG.md`](../docs/operations/release/CHANGELOG.md).

Do not place these here:

- repo-wide docs, decisions, or runbooks: use [`docs/`](../docs/), [`rules/`](../rules/), or
  [`openspec/`](../openspec/).
- test suites or snapshots: use [`tests/`](../tests/).
- generated artifacts, reports, caches, or local data: use `var/`.
- shared non-package resource packs: use [`resources/`](../resources/).
- package roots never own release history; keep it only in
  [`docs/operations/release/CHANGELOG.md`](../docs/operations/release/CHANGELOG.md), and link both
  it and [`docs/operations/release/README.md`](../docs/operations/release/README.md) from each
  package README. Do not add release-history-like files (`CHANGELOG.md`, `HISTORY.md`, `NEWS.md`,
  `RELEASE_HISTORY.md`, and similar), forwarding stubs, or any secondary release-history surface.

---

## Semantic Adjacency

- Keep each package root thin; prefer semantic subpackages before adding wide sibling module
  surfaces.
- Introduce a new package only for a durable owned subject, not for temporary migration residue.
- Keep optional integrations in extension packages rather than widening core packages.

---

## References

- [docs/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md][ref-1]
- [docs/guides/reference/package-metadata-policy.md][ref-2]
- [docs/guides/reference/repo-layout.md](../docs/guides/reference/repo-layout.md)

[ref-1]: ../docs/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md
[ref-2]: ../docs/guides/reference/package-metadata-policy.md
