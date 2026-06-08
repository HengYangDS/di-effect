# Proposal: Dependency And Tooling Latest Stable Refresh For Python 3.12+

---

## Why

The repository dependency and tooling surfaces need one bounded refresh cycle that keeps Python
3.12+ as the runtime floor while moving directly managed package, hook, lock, npm, CI, and container
tool versions to the latest stable versions that resolve under the existing compatibility lanes.

The work must stay on the maintainer route: local task worktree, local closeout, maintainer push to
`dev` and `master`, and remote CI verification for the final pushed SHA.

---

## What Changes

In scope:

- Audit direct dependency authority surfaces, including package metadata, dev requirement tables,
  optional profile constraints, pre-commit hook revisions, npm lock surfaces, CI images, Docker
  Compose images, and host-env locks.
- Upgrade directly managed Python and non-Python tool versions to the latest stable compatible
  releases for Python 3.12+.
- Regenerate generated requirement projections and lockfiles from the repository command-plane
  authorities.
- Preserve explicit compatibility caps when the resolver proves that an upstream package still
  requires them.
- Verify local gates, close out through the local task-branch workflow, push via maintainer
  privileges, and verify remote CI on both `dev` and `master`.

Out of scope:

- Submit-branch publication or remote publication of `task/*` or `integration/*`.
- Architecture, DocOS, OpenSpec topology, or docs governance cleanup that is not a direct blocker
  for the dependency/tooling refresh.
- Raising the Python runtime floor above 3.12.
- Admitting new frameworks into production semantics solely because an optional resolver lane can
  install them.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=dependency-tooling-latest-stable-py312; reuse=extend;
  change=runtime readiness requires dependency, tool, lock, hook, npm, CI, and container version
  surfaces to refresh through latest stable Python 3.12+ compatible authorities with documented
  resolver exceptions; facet:lifecycle=runtime,validation; facet:surface=cli;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `pyproject.toml`
  - `packages/*/pyproject.toml`
  - `.config/requirements/requirements-*.txt`
  - `.config/requirements/requirements-*.lock`
  - `.pre-commit-config.yaml`
  - `.pre-commit-fast.yaml`
  - `.gitlab-ci.yml`
  - `.config/ci/templates/hosted/*.yml`
  - `pixi.toml`
  - `pixi.lock`
  - `tools/**/Dockerfile`
  - `tools/**/docker-compose*.yml`
  - `tools/likec4/package.json`
  - `tools/likec4/package-lock.json`

- Interfaces, migrations, or operational risks:

  - Resolver upgrades may expose upstream incompatibilities; caps stay only when lock/proof output
    shows a concrete upstream constraint.
  - Tool upgrades may change lint/type-check behavior; only direct blockers are in scope for
    repair.
  - Container image tags are refreshed only where stable tags can be verified and existing local
    runtime contracts remain intact.
