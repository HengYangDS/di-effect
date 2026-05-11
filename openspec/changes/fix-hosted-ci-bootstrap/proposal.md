# Proposal: Fix Hosted CI Bootstrap

---

## Why

Hosted GitLab CI failed before reaching repository gates because clean `python:3.12-slim`
containers could not resolve the repository `di-effect` wrapper. Local validation also allowed
system Python overrides and local GitLab emulation was able to collapse changed-scope evidence to
zero files, masking failures that remote CI would still hit.

This change makes hosted bootstrap, local wrapper behavior, and GitLab local emulation share one
explicit proof contract so local simulation fails for the same reasons remote CI would fail.

---

## What Changes

In scope:

- Add hosted GitLab bootstrap that exposes the repository wrapper on `PATH` and binds the container
  Python interpreter intentionally.
- Reject accidental local `DI_EFFECT_PYTHON=python3` usage unless it points at the canonical pixi
  host environment or an explicit break-glass override is set.
- Preserve host materialized governance-facts scope in GitLab local emulation and pass it explicitly
  to fast policy and changed-test stages.
- Restore the repo-local MCP smoke command and run it before policy on hosted/local
  MCP-sensitive CI scopes so service evidence is prepared outside Docker-only smoke paths.
- Keep RepoOS ontology checks focused on tracked projections instead of requiring ignored
  `var/artifacts` state in fresh CI.

Out of scope:

- Publishing branches or changing remote GitLab project settings.
- Closing unrelated `task/*` branches or the future `design-prep` branch.
- Replacing the existing OpenSpec or policy gate model.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=hosted-ci-bootstrap-and-local-emulation; reuse=extend;
  change=clean hosted CI containers and local GitLab emulation must resolve the canonical wrapper,
  Python runtime, and governance-facts changed scope through explicit repository-owned contracts
- `repo-ontology-governance`: subject=repo-ontology-runtime-projection-checks; reuse=extend;
  change=RepoOS generated checks must not require ignored runtime-state JSON to exist in fresh CI
  while retaining validation for tracked generated projections
- `proof-lane-execution`: subject=hosted-mcp-sensitive-proof-lane-evidence; reuse=extend;
  change=hosted and emulated policy lanes must use runner-safe repo-local MCP smoke to prepare
  service evidence before policy gates inspect MCP-sensitive changed scopes

---

## Impact

- Affected code/tests:

  - `di-effect`
  - `.config/ci/gitlab-ci.yml.template`
  - `.config/ci/github-actions.yml.template`
  - `.config/ci/gitlab-ci.local.yml`
  - `.config/ci/gitlab-ci.local.matrix.yml`
  - `.github/workflows/ci.yml`
  - `.gitlab-ci.yml`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations/smoke/command.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/repo_ontology/generation.py`
  - `tests/unit/di_effect_tooling/test_mcp_smoke_command.py`
  - `tests/unit/di_effect_tooling/repo/ci/`
  - `tests/unit/di_effect_tooling/repo_ontology/`

- Interfaces, migrations, or operational risks:

  - Hosted CI continues using container Python intentionally through `DI_EFFECT_PYTHON=python`.
  - Local host runs must use the pixi-backed wrapper path unless break-glass is explicit.
  - GitLab local fast runs now exercise real changed scope and can expose gates previously hidden by
    empty-scope emulation.
