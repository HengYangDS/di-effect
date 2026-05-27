# Proposal: CI Node Bootstrap Retry

---

## Why

Hosted GitLab `master/docs` failed on commit `85d417724` before repo docs checks started. The trace
shows checkout, cache restore, dependency install, and `di-effect repo check runtime dev-toolchain`
all succeeded; the first failure was the NodeSource key fetch in `.install_node_24`:
`curl: (35) TLS connect error` followed by `gpg: no valid OpenPGP data found.`

The same SHA passed on `dev`, and the failed `master/docs` job succeeded after retry. That rules out
a repository docs defect and narrows the root cause to external HTTPS bootstrap fragility in the CI
script. The script also streamed downloads directly into consumers, so a partial response could
become a misleading downstream `gpg`, `tar`, or `gzip` error.

---

## What Changes

In scope:

- Add one repo-owned CI download helper with bounded retry, timeout controls, temp-file staging, and
  non-empty output checks.
- Centralize NodeSource apt bootstrap in one CI script that downloads the key through the helper
  before GPG dearmor.
- Route hosted GitLab, hosted GitHub helper binary downloads, GitLab local, and local `act`
  bootstrap through the shared helper/scripts.
- Add regression tests that forbid raw `curl -fsSL` and streaming `curl | gpg/tar/gzip` in CI YAML.
- Update CI documentation and runtime-readiness spec coverage.

Out of scope:

- Changing Node provider, package manager, runner image, or remote CI topology.
- Introducing a registry, daemon, cache service, or alternate CI framework.
- Skipping or weakening any local, pre-push, or hosted gate.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=ci-external-bootstrap-downloads; reuse=extract; change=CI external
  bootstrap downloads are staged through one bounded retry helper before archive extraction, GPG
  dearmor, or executable use; facet:lifecycle=runtime,validation; facet:surface=cli;
  facet:execution=host; facet:consumer=agent; facet:authority=repo-local

---

## Impact

- Affected surfaces:

  - `.config/ci/download_file.sh`
  - `.config/ci/install_node_from_nodesource.sh`
  - `.config/ci/gitlab-ci.yml.template`
  - `.gitlab-ci.yml`
  - `.config/ci/github-actions.yml.template`
  - `.github/workflows/ci.yml`
  - `.config/ci/gitlab-ci.local.yml`
  - `.config/ci/act.local.yml`
  - `.config/ci/README.md`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`
  - `openspec/specs/runtime-readiness/spec.md`

- Operational risk:

  - Transient external downloads can take longer because they retry before failing.
  - Hard failures still fail closed with the original download URL and bounded attempt count.
