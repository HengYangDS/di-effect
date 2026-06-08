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
  and [`CHANGELOG.md`](../CHANGELOG.md).

Do not place these here:

- repo-wide docs, decisions, or runbooks: use [`docs/`](../docs), [`rules/`](../rules), or
  [`openspec/`](../openspec).
- test suites or snapshots: use [`tests/`](../tests).
- generated artifacts, reports, caches, or local data: use `var/`.
- shared non-package resource packs: use [`resources/`](../resources).
- package roots never own release history; keep it only in [`CHANGELOG.md`](../CHANGELOG.md), and
  link both it and [`docs/operations/release/README.md`](../docs/operations/release/README.md) from
  each package README. Do not add release-history-like files (`CHANGELOG.md`, `HISTORY.md`,
  `NEWS.md`, `RELEASE_HISTORY.md`, and similar), forwarding stubs, or any secondary release-history
  surface.

---

## Semantic Adjacency

- Keep each package root thin; prefer semantic subpackages before adding wide sibling module
  surfaces.
- Introduce a new package only for a durable owned subject, not for temporary migration residue.
- Keep optional integrations in extension packages rather than widening core packages.

## DI-Effect Placement Rules

Packages are realization shells below the repository kernel. New terminal implementation code must
use the shared DI-Effect grammar before package convenience:

```text
declaration -> contract or IR -> EffectProgram -> injected handler env -> Result -> evidence -> Chronicle
```

- Put provider-neutral declarations, schemas, IR records, and artifact envelopes in
  `di-effect-contracts`.
- Put execution substrate such as `Result`, `Effect`, `Computation`, injector, policy substrate, and
  scope/runtime primitives in `di-effect-core`.
- Put subject, transition, evidence, Chronicle, and repository governance meaning in
  `di-effect-governance`.
- Put CLI, MCP, API, web, and other invocation shapes in `di-effect-surface` or the current
  canonical surface package while the topology is migrating.
- Put provider SDK payload translation and backend clients in `di-effect-adapters`.
- Put automation, generation, packaging, docsops, and checks in `di-effect-tooling` after semantic
  ownership has been assigned elsewhere.

Do not keep semantic decisions in a package only because the first implementation lived there. A
package move is converged only when it names the subject owner, contract or IR authority, effect
boundary, event and clock binding, proof closure, and local mechanism deletion target.

---

## References

- [docs/decisions/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md][adr-package-ontology]
- [docs/guides/reference/package-metadata-policy.md][guide-package-metadata-policy]
- [docs/guides/reference/repo-layout.md](../docs/guides/reference/repo-layout.md)

[adr-package-ontology]: ../docs/decisions/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md
[guide-package-metadata-policy]: ../docs/guides/reference/package-metadata-policy.md
