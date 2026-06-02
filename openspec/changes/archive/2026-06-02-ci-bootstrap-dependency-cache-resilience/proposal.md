# Proposal: CI Bootstrap Dependency Cache Resilience

---

## Why

GitLab pipelines `2282` and `2283` for commit `683f614b0` failed after the pydoclint runtime
compatibility fix was already in place. The traces showed hosted bootstrap fragility rather than a
repo code failure:

- `tests` failed before repo tooling started because the shared GitLab checkout bootstrap ran raw
  `apt-get update` and then could not locate `git` after Debian index fetches failed.
- `docs`, `architecture`, and `precommit` repeatedly downloaded the Node 24 `.deb` from NodeSource
  and failed on SSL EOF / broken-pipe responses.
- dependency caches restored successfully, but Node was not part of the dependency cache, so every
  Node-consuming job paid the same external package download risk.

Late remote CI failures of this shape need to move into repo-owned bootstrap contracts instead of
remaining runner folklore.

## What Changes

In scope:

- Add a shared CI system-package installer that owns apt/apk/microdnf package bootstrap, bounded
  retries, and strict apt-index failure detection.
- Route GitLab hosted and local emulator checkout package bootstrap through that shared installer.
- Change the Node installer to prefer a repo-cached official Node binary archive, verify it against
  `SHASUMS256.txt`, link `node`/`npm`/`npx` into the stable CI tool bin, and keep NodeSource apt as
  a fallback rather than the normal path.
- Add the Node archive cache to the hosted GitLab dependency cache and seed it with a GitLab-visible
  sentinel.
- Add contract tests covering the shared package helper, GitLab template projection, Node cache
  semantics, and dependency cache shape.

Out of scope:

- Replacing Node or Mermaid tooling.
- Changing `.node-version`.
- Reworking Python dependency lock ownership.
- Introducing a custom CI image.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-ci-bootstrap-dependency-resilience; reuse=extend;
  change=the existing CI bootstrap scripts remain the owner, with external package and Node runtime
  acquisition moved to shared, cache-aware helper paths.

## Impact

- CI scripts:

  - `.config/ci/scripts/install_system_packages.sh`
  - `.config/ci/scripts/install_node_from_nodesource.sh`
  - `.config/ci/scripts/ensure_policy_cache_surfaces.sh`

- CI templates/projections:

  - `.config/ci/templates/hosted/gitlab-ci.yml`
  - `.gitlab-ci.yml`
  - `.config/ci/emulators/gitlab.yml`
  - `.config/ci/emulators/gitlab.matrix.yml`
  - `.config/ci/emulators/act.yml`

- Governance config:

  - `.config/tooling/repo/config_layout.toml`

- Tests:

  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`
  - `tests/unit/di_effect_tooling/repo/config/test_layout_policy.py`

- OpenSpec:

  - `openspec/specs/proof-lane-execution/spec.md`
