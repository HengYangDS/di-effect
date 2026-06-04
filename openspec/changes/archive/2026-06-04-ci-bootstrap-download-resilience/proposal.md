# Proposal: CI Bootstrap Download Resilience

---

## Why

Remote CI just exposed a repeated late failure class: hosted jobs passed local gates, then stalled
in GitLab while Python and release-binary bootstraps retried external downloads. Manual runner image
warming recovered the pipeline, but Tao requires repeated late failures to move earlier into
construction or changed-scope proof.

## What Changes

- Make the CI Python dependency helper own the pip and uv package-index contract so `uv pip install`
  does not silently resolve against the default PyPI index when the CI job selected a mirror.
- Add one shared CI release-binary bootstrap helper for tools such as `actionlint`, `taplo`,
  `shfmt`, and `gitleaks`, with cache-backed archive downloads and stable `var/tools/ci/bin` links.
- Update hosted GitLab and GitHub templates to use the shared helper instead of inlining tool
  extraction logic, and bind local emulators to the same package-index input before dependency
  install.
- Extend CI bootstrap policy tests and runtime readiness spec coverage so the regression is blocked
  before commit or CI template publication.

## Non-Goals

- No runner image rebuild contract or private package mirror rollout.
- No dependency version upgrade.
- No broad CI stage redesign.

## Reuse Decision

- Reuse `.config/ci/scripts/download_file.sh` for bounded retries and non-empty staging.
- Extend `.config/ci/scripts/install_python_dependencies.sh` as the existing Python dependency
  bootstrap owner.
- Add only the missing release-binary helper because the current inline template blocks have no
  canonical owner.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=ci-bootstrap-download-resilience; reuse=extend; change=hosted CI
  bootstrap and local emulator proof MUST bind pip and uv package-index selection through one
  repo-owned Python dependency helper and hosted CI MUST install release-binary tools through one
  cache-backed CI binary helper; facet: surface=ci; facet:lifecycle=validation

## Impact

- CI scripts:

  - `.config/ci/scripts/install_python_dependencies.sh`
  - `.config/ci/scripts/install_ci_binary_tool.sh`

- CI templates and projections:

  - `.config/ci/templates/hosted/gitlab-ci.yml`
  - `.config/ci/templates/hosted/github-actions.yml`
  - `.gitlab-ci.yml`
  - `.github/workflows/ci.yml`

- Policy/config tests:

  - `tests/unit/di_effect_tooling/repo/ci/test_bootstrap_download_resilience.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`
  - `tests/unit/di_effect_tooling/repo/config/test_layout_policy.py`

- OpenSpec:

  - `openspec/specs/runtime-readiness/spec.md`
