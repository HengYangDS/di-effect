# Proposal: CI System Package Cache Retry Status

---

## Why

GitLab pipelines `2284` and `2285` for commit `364f6db84` moved past the previous NodeSource
download failure but exposed a sharper system-package bootstrap defect. Hosted job traces showed
Debian apt index fetches failing repeatedly, while the retry helper logged
`Command failed with status 0` and then continued into `apt install`, where `git` could not be
located.

That means two things were still missing from the mechanism:

- The retry wrapper did not preserve the failed command status after an `if` compound command.
- Apt lists and archives were not part of the hosted dependency cache, so every slim-image job could
  cold-hit Debian package indexes independently.

## What Changes

In scope:

- Fix the shared system-package retry wrapper so failed command status is captured before retry and
  final exit.
- Store apt lists and package archives under `var/cache/apt`.
- Add `var/cache/apt` to hosted GitLab dependency cache paths and visible cache-surface sentinels.
- Allow transient apt index warnings to continue only when a restored apt list cache is available.
- Add subprocess-backed tests that reproduce cold-cache apt warning failure and warm-cache
  continuation.

Out of scope:

- Introducing a custom hosted CI image.
- Replacing Debian apt as the slim-image package manager.
- Changing Python runtime lanes or Node runtime selection.
- Reworking the broader CI stage graph.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-ci-system-package-cache; reuse=extend; change=the existing
  hosted CI bootstrap helper must preserve retry exit status and persist apt package indexes in the
  dependency cache.

## Impact

- CI scripts:

  - `.config/ci/scripts/install_system_packages.sh`
  - `.config/ci/scripts/ensure_policy_cache_surfaces.sh`

- CI templates/projections:

  - `.config/ci/templates/hosted/gitlab-ci.yml`
  - `.gitlab-ci.yml`

- Tests:

  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`

- OpenSpec:

  - `openspec/specs/proof-lane-execution/spec.md`
