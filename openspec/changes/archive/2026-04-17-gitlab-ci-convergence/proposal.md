# Proposal: GitLab CI Convergence

---

## Why

The current `dev` branch carries a GitLab CI surface that does not converge with the local proof
path. Hosted and local matrices still advertise unsupported Python minors, the GitLab bootstrap can
choose a dev lockfile that omits required direct dependencies, and the local pre-push mirror no
longer enforces the universal gate by default.

At the same time, several governed script entrypoints still fail when executed through
`python scripts/...` on a clean checkout because they import tracked package surfaces before the
repo-local bootstrap path is visible. That failure leaks into CI validation wrappers and quality
inventory entrypoints, so CI recovery requires both proof-lane and runtime-loading fixes.

---

## What Changes

In scope:

- converge GitLab and local CI matrices on the supported Python 3.6-3.13 surface
- make hosted and local fast-lane bootstrap install the authoritative dev requirements manifest
- make hosted diff-aware MCP smoke escalate provider-specific services only when the corresponding
  hosted runtime env is explicitly configured
- restore default universal-gate enforcement in the pre-push mirror path
- add the missing tracked runtime dependencies and compatibility fixes required by the converged CI
  surface
- keep governed `scripts/generate`, `scripts/maintenance`, and `scripts/run` entrypoints runnable
  through direct `python scripts/...` execution while continuing to delegate behavior to package
  owners
- prevent nested non-checkout report roots from borrowing sibling worktree artifacts during skill
  discovery

Out of scope:

- redesigning the broader GitLab pipeline topology beyond the failing convergence slice
- broadening hosted or local proof lanes beyond the tracked Python 3.6-3.13 support window
- changing GitHub Actions proof surfaces
- introducing script-private business logic instead of package-owned runtime helpers

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=gitlab-ci-convergence; reuse=extend; change=hosted GitLab and
  local CI proof lanes MUST converge on the supported Python runtime matrix, the authoritative dev
  dependency manifest, and the restored universal-gate mirror so the same proof slice stays
  executable locally and remotely; facet:lifecycle=validation,runtime; facet:surface=cli;
  facet:authority=repo-local
- `runtime-boundary-loading`: subject=direct-script-entrypoint-bootstrap; reuse=extend;
  change=governed direct script entrypoints MUST bootstrap tracked repo and package imports before
  package-owned runtime helpers are imported, while nested non-checkout skill-discovery roots MUST
  not resolve sibling worktree artifacts as if they were checkout roots; facet:lifecycle=runtime,validation;
  facet:surface=cli; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `.gitlab-ci.yml`
  - `.config/ci/gitlab-ci.local.yml`
  - `.config/ci/gitlab-ci.local.matrix.yml`
  - `.config/ci/act.local.matrix.yml`
  - `.config/requirements/requirements-dev.txt`
  - `.githooks/_pre_push/flow.py`
  - `.githooks/pre-push`
  - `packages/di-effect-adapters/pyproject.toml`
  - `packages/di-effect-compat/pyproject.toml`
  - `packages/di-effect-compat/src/di_effect_compat/map_backend.py`
  - `packages/di-effect-compat/src/di_effect_compat/set_backend.py`
  - `packages/di-effect-core/src/di_effect_core/result/combinators.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/skill_discovery/resolution.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/mcp_service_scope.py`
  - `scripts/checks/check_doc_anchors.py`
  - `scripts/checks/check_mermaid_render.py`
  - `scripts/generate/_quality_tool_inventory_runtime.py`
  - `scripts/generate/generate_quality_tool_inventory.py`
  - `scripts/maintenance/_maintenance_runtime_bootstrap.py`
  - `scripts/maintenance/gitlab_ci_validation.py`
  - `scripts/maintenance/hosted_ci_validation.py`
  - `scripts/maintenance/update_doc_auto_blocks.py`
  - `scripts/run/_run_runtime_bootstrap.py`
  - `scripts/run/run_ci_pipeline.py`
  - `scripts/run/run_mcp_smoke.py`
  - `scripts/run/run_quality_advisory_audits.py`
  - `scripts/run/run_youtrack_admin_recovery.py`
  - `scripts/sync/sync_local_mcp_config.py`
  - `tests/unit/scripts/test_run_ci_pipeline.py`
  - `tests/unit/scripts/test_script_entrypoint_bootstrap.py`
  - `tests/unit/scripts/test_discover_skill_opportunities_primary_root.py`
  - `tests/unit/scripts/test_check_doc_anchors.py`
  - `tests/unit/scripts/test_run_mcp_smoke.py`
  - `tests/unit/di_effect_compat/test_compat_imports.py`
  - `tests/unit/scripts/test_sync_local_mcp_config.py`
  - `tests/unit/scripts/test_update_doc_auto_blocks.py`
  - `docs/architecture/framework-overview.md`
  - `docs/_meta/catalog.json`

- Interfaces, migrations, or operational risks:

  - hosted GitLab runners now install from `requirements-dev.txt` instead of preferring an
    incomplete dev lockfile on Python 3.12
  - hosted diff-aware MCP smoke no longer treats the tracked repo-local YouTrack localhost sample
    as a mandatory runtime when `YOUTRACK_MCP_*` is not configured in CI
  - direct `python scripts/... --help` execution becomes part of the maintained runtime contract for
    the touched validation entrypoints
  - nested temp report roots stop inheriting sibling coverage or summary artifacts from a parent
    checkout, which narrows skill-discovery evidence to the configured root only
