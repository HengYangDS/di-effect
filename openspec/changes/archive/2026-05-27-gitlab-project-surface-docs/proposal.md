# Proposal: GitLab Project Surface Docs

---

## Why

GitLab project overview discovery depends on conventional repository root surfaces. The repository
had the right content, but two important documents lived under `docs/`: the contribution guide and
the changelog. That made the GitLab project surface incomplete and also left an unnecessary naming
exception in the governed docs tree.

The right boundary is simple:

- root `README.md`, `LICENSE`, `.gitlab-ci.yml`, `CHANGELOG.md`, and `CONTRIBUTING.md` are the
  provider-discovered project surface;
- `docs/` remains the governed documentation corpus with lowercase semantic filenames;
- GitLab Wiki is a remote navigation projection that points back to tracked truth rather than a
  second documentation authority.

---

## What Changes

In scope:

- Promote changelog and contributor guidance to root `CHANGELOG.md` and `CONTRIBUTING.md`.
- Remove the retired lowercase docs paths from DocOS registry and generated docs projections.
- Update release tooling so package release history reads and validates root `CHANGELOG.md`.
- Extend the existing repo-root layout policy so the GitLab project surface files are required, not
  merely allowed.
- Publish a minimal GitLab Wiki home page that links back to tracked root/docs surfaces.

Out of scope:

- Adding forwarding stubs under `docs/`.
- Treating GitLab Wiki content as canonical tracked documentation.
- Changing branch-promotion roles or hosted CI job behavior.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=gitlab-project-surface-docs; reuse=extend;
  change=provider-discovered project docs live at repository root while DocOS remains scoped to
  governed `docs/` content; facet:surface=docs; facet:lifecycle=validation
- `package-isolation`: subject=release-history-root-surface; reuse=extend; change=release history
  tooling uses root `CHANGELOG.md` as the central package release-history surface;
  facet:surface=docs; facet:lifecycle=validation
- `repo-ontology-governance`: subject=repo-root-project-surfaces; reuse=extend; change=repo-root
  layout policy requires the GitLab project surface files; facet:surface=schema;
  facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `CHANGELOG.md`
  - `CONTRIBUTING.md`
  - `README.md`
  - `.config/tooling/repo/doc_naming.toml`
  - `.config/tooling/repo/repo_root_layout.toml`
  - `docs/_meta/registry.toml`
  - `docs/_meta/catalog.json`
  - `docs/_generated/all_docs.rst`
  - release tooling under `packages/di-effect-tooling/src/di_effect_tooling/docs/release/`
  - package release-history checks under
    `packages/di-effect-tooling/src/di_effect_tooling/repo/package/`
  - focused docs, release, naming, and root-layout tests

- Interfaces, migrations, or operational risks:

  - Existing links to the old docs changelog or docs onboarding contribution guide must move to the
    root files.
  - GitLab Wiki content is maintained through the GitLab API as a provider projection; tracked docs
    remain the source of truth.
