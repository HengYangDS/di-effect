# Proposal: CI Apt Independent Hosted Bootstrap

---

## Why

GitLab pipelines `2286` and `2287` for commit `fd91792e4` proved that the previous apt-cache
hardening still left a late hosted-CI failure. The runner recovered, portability lanes passed, but
policy, docs, architecture, and tests failed before repo validation because each default
`python:3.12-slim` job needed `git` or CA certificates from Debian apt. The job traces showed
`apt-get update` returning warning-only partial index failures for every attempt, and the restored
dependency cache did not yet contain usable apt lists.

The mechanism must therefore stop treating Debian apt availability as the default hosted proof-lane
precondition. Apt remains a fallback for genuinely missing packages, but ordinary proof lanes should
start from an image and helper set that already satisfies the minimum Git/curl/CA bootstrap.

## What Changes

In scope:

- Use the non-slim `python:3.12` hosted GitLab default image so default jobs have `git`, `curl`, and
  CA certificates before repo-owned scripts run.
- Keep portability lanes on `python:${PYTHON_VERSION}` so 3.12 remains the runtime floor and
  3.13/3.14 remain portability lanes.
- Make the Node binary bootstrap call the shared system-package helper only when `curl`, CA
  certificates, or `gpg` are actually missing.
- Make ShellCheck installation prefer a cached official release binary under `var/cache/shellcheck`,
  with apt/apk only as fallback.
- Persist the ShellCheck binary cache with the hosted dependency cache.
- Narrow Mermaid browser bootstrap selection so generic `.config/ci` changes do not force an apt
  Chromium install when Mermaid rendering is not selected.
- Update the CI runtime policy checker so the non-slim hosted GitLab default image is enforced by
  policy instead of treated as drift.

Out of scope:

- Building or publishing a custom CI image.
- Replacing the full Mermaid/Chromium browser provisioning model.
- Changing Python runtime policy or portability matrix semantics.
- Migrating CLI framework surfaces such as Cyclopts.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-ci-bootstrap; reuse=extend; change=hosted GitLab default
  proof lanes must not cold-depend on Debian apt before repo validation can start.
- `runtime-readiness`: subject=hosted-non-portability-runtime; reuse=extend; change=default hosted
  GitLab runtime lanes use an image that already satisfies the Git/curl/CA bootstrap floor.

## Impact

- CI scripts:

  - `.config/ci/scripts/install_node_from_nodesource.sh`
  - `.config/ci/scripts/install_shellcheck.sh`
  - `.config/ci/scripts/install_mermaid_browser.sh`
  - `.config/ci/scripts/ensure_policy_cache_surfaces.sh`

- CI templates/projections:

  - `.config/ci/templates/hosted/gitlab-ci.yml`
  - `.gitlab-ci.yml`

- Tests:

  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_hosted_bootstrap_runtime.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_python_runtime_policy.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_runtime_policy.py`

- Policy:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/config/ci_runtime_policy.py
    ```

- OpenSpec:

  - `openspec/specs/proof-lane-execution/spec.md`
  - `openspec/specs/runtime-readiness/spec.md`
