# Proposal: Rename architecture planning boundary

---

## Why

The architecture corpus no longer owns roadmap or delivery-phase planning content, but the remaining
`implementation-roadmap.md` filename still invited readers and tooling to treat the file as a
roadmap surface. The document body already acted as a boundary note; the path and surrounding
references should express the same stable subject.

The architecture audit also found stale `core/00` through `core/06` redirect entries whose targets
no longer exist. Keeping those redirects contradicts the current rule that removed architecture
section trees are not compatibility surfaces.

---

## What Changes

In scope:

- Rename the architecture boundary document from `implementation-roadmap.md` to
  `planning-boundary.md`.
- Update architecture, guide, ADR, planning, registry, and Sphinx references to the new path.
- Update the design-doc count synchronization helper and focused unit test to recognize the new
  boundary filename.
- Remove stale `core/00` through `core/06` redirect rows that point at non-live architecture paths.

Out of scope:

- Adding roadmap content back into `docs/architecture`.
- Preserving redirects for removed architecture section trees.
- Changing runtime package behavior.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=architecture-planning-boundary-identity; reuse=extend; change=the
  architecture planning boundary document path and supporting sync tooling use stable planning
  boundary identity instead of roadmap wording; facet:surface=docs; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `docs/architecture/planning-boundary.md`
  - `docs/architecture/README.md`
  - `docs/architecture/framework-overview.md`
  - `docs/_meta/redirects.toml`
  - `docs/index.rst`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/sync/design_doc_counts.py
    ```

  - `tests/unit/di_effect_tooling/repo/docs/governance/sync/test_design_doc_counts.py`

- Interfaces, migrations, or operational risks:

  - Internal documentation links move to `docs/architecture/planning-boundary.md`.
  - No external compatibility path is retained because the repository is not published and removed
    architecture paths are not active contracts.
