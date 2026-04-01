# Proposal: Converge MCP Runtime Boundaries In CI

---

## Why

The local GitLab Docker runner now executes the branch pipeline with Linux `python:3.12-slim`
containers. Two separate drifts surfaced immediately:

1. the proof lane assumed `git` and `curl` already existed in slim job images; and
1. recent MCP/runtime helper additions crossed governed module boundaries without matching
   module-scope ownership or wrapper surfaces.

That combination meant the pipeline failed before it could prove the intended MCP/runtime behavior.
The repository needs the CI bootstrap and same-assembly import contracts to converge on the current
runtime design.

Once those hosted-lane regressions were cleared, the compat matrix exposed a second drift: Python
3.6-3.9 lanes no longer shared a coherent bootstrap. Generated dev requirements pulled
interpreter-incompatible tool versions, several runtime helpers tripped Python 3.6 syntax/runtime
edges, and one governance output-contract test still targeted a retired CLI surface.

The final low-floor pass exposed a third convergence gap inside the same runtime boundary: proof
lanes still depended on unbounded SSOT markdown scans, direct `time.time_ns()` calls in reusable
hook/shadow helpers, and a Py3.6-specific Click completion import shape that bypassed the governed
CLI framework import surface.

---

## What Changes

In scope:

- Bootstrap `git`, `curl`, and CA certificates in GitLab Linux proof lanes when a slim base image
  does not already provide them.
- Move MCP client path defaults into a governed config helper so report builders do not import
  runtime-only modules directly.
- Route MCP CLI repo-root, PYTHONPATH, and work-provider runtime probe access through `mcp.runtime`
  wrappers instead of direct cross-scope imports.
- Add one governed repo worktree catalog helper and align module dependency contracts with the
  current MCP/report/worktree helper ownership.
- Restore low-version compat lane execution by aligning generated requirements, runtime typing
  helpers, legacy compatibility exports, and governance/MCP smoke tests with the declared Python
  3.6-3.9 support envelope.

Out of scope:

- Changing MCP command semantics, profile selection, or rendered payload structure.
- Reworking broader RepoOS module governance outside the touched MCP/report/worktree helpers.
- Changing hosted runner policy beyond the shared Linux base-tool bootstrap.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `layer-direction`: change=governed MCP CLI, report, and repo env helpers must resolve same-assembly
  imports through declared wrapper or config scopes and every imported helper target must belong to
  an explicit module dependency scope; facet:surface=mcp,repo-tooling; facet:lifecycle=implementation,validation
- `proof-lane-execution`: change=GitLab Linux proof lanes that start from slim Python images must
  bootstrap required base tools before gitleaks or policy steps download external tooling or inspect
  git state; facet:surface=gitlab-ci; facet:execution=container; facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `.config/ci/gitlab-ci.yml.template`
  - `.gitlab-ci.yml`
  - `.config/tooling/repo/module_dependency_contracts.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/config/mcp_clients.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/cli/mcp_report_sections.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/__main__.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/bootstrap.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/clients.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/provider_probe.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/ssot.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/env.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/worktree_catalog.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/worktree_runtime.py`
  - `packages/di-effect-compat/src/di_effect_compat/attrs.py`
  - `packages/di-effect-compat/src/di_effect_compat/map_backend.py`
  - `packages/di-effect-core/src/di_effect_core/config/env.py`
  - `packages/di-effect-core/src/di_effect_core/result/base.py`
  - `packages/di-effect-core/src/di_effect_core/result/combinators.py`
  - `packages/di-effect-core/src/di_effect_core/result/safe.py`
  - `packages/di-effect-stdlib/src/di_effect_stdlib/config/base.py`
  - `packages/di-effect-stdlib/src/di_effect_stdlib/config/env.py`
  - `packages/di-effect-stdlib/src/di_effect_stdlib/logging/core.py`
  - `packages/di-effect-tooling/pyproject.toml`
  - `.githooks/_shadow_batch.py`
  - `scripts/generate/generate_completions.py`
  - `scripts/run/docker_shadow_exec_shared.py`
  - `scripts/run/run_policy.py`
  - `tests/unit/di_effect_tooling/test_mcp_smoke.py`
  - `tests/unit/di_effect_tooling/test_mcp_servers_ssot.py`
  - `tests/unit/scripts/test_check_section_governance_outputs.py`
  - `tests/unit/scripts/test_generate_completions.py`
  - `tests/unit/scripts/test_pre_commit_hook_shadow.py`
  - `tests/unit/scripts/test_run_docker_shadow_exec.py`
  - `tests/unit/di_effect_tooling/test_worktree_runtime.py`

- Interfaces, migrations, or operational risks:

  - MCP user-facing commands stay stable; the change is ownership and bootstrap convergence only.
  - GitLab Linux jobs now tolerate slimmer base images without silently depending on preinstalled
    packages.
  - Compat-matrix lanes now install interpreter-appropriate dev dependencies and avoid Python 3.6
    runtime traps while keeping MCP smoke coverage on Python 3.9+ where the runtime dependencies
    are supported.
  - Low-floor proof helpers now keep shared shadow roots, pycache staging paths, SSOT search, and
    CLI completion rendering inside version-compatible and governed runtime boundaries.
  - Module dependency contracts now describe the actual helper routing used by MCP/report/worktree
    code, reducing future policy regressions.
