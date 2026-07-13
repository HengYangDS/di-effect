# Proposal: Node 26 Runtime Contract

---

## Why

Homebrew already provides the workstation's latest-stable Node 26 baseline, yet the repository
still had a root selector that could activate a second, obsolete project runtime through Mise.

The repository must express one current Node contract without a project selector: LikeC4 metadata,
hosted CI, and the GitLab bootstrap default admit Node 26; generated CI follows its template rather
than a version-labelled anchor.

---

## What Changes

In scope:

- Remove the root `.node-version` selector.
- Require Node `>=26` in LikeC4 package and lock-root metadata.
- Rename the GitLab Node bootstrap YAML anchor to a version-neutral name and regenerate its tracked
  projection.
- Preserve Node 26 selection and CI-anchor invariants with focused tests and actual LikeC4 Mermaid
  generation evidence.

Out of scope:

- Installing a second Node runtime through Mise or changing the Homebrew global execution owner.
- Changing dependency versions, LikeC4 models, NodeSource fallback semantics, or CI bootstrap
  download verification.
- Removing Mise Node 24 before every project selector has migrated and passed its own validation.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=node-runtime-selection-contract; reuse=extend;
  change=LikeC4 metadata and generated CI bootstrap projection express Node 26 through one
  selector-free runtime contract; facet:lifecycle=runtime,validation;
  facet:surface=schema,docs; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `.node-version`
  - `tools/likec4/package.json`
  - `tools/likec4/package-lock.json`
  - `.config/ci/templates/hosted/gitlab-ci.yml`
  - `.gitlab-ci.yml`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`

- Interfaces, migrations, or operational risks:

  - CI resolves the explicit Node 26 contract from source-controlled configuration.
  - Node 24 remains only as a temporary host migration dependency until all external project
    selectors are proven on Node 26.
