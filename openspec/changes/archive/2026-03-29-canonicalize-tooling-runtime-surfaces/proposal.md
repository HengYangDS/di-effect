# Proposal: Canonicalize tooling runtime surfaces

______________________________________________________________________

## Why

The repository had multiple proof and runtime entrypoints reusing shared logic through
`scripts.*` modules and private helpers. That made orchestration scripts own library behavior,
blurred runtime-loading boundaries, and left proof surfaces depending on non-canonical script
modules.

Docker autonomy runtime operations, GitLab validation readiness, external quality tool catalog
resolution, advisory audit planning, and quality inventory coverage all needed reuse across
multiple entrypoints. That reuse belongs in package-owned canonical surfaces under
`di_effect_tooling.repo`, not in script-local helper layers.

The repository needs one clear rule: scripts remain thin Typer entrypoints, while reusable repo
runtime logic lives in package modules that can be shared across host and container flows.

______________________________________________________________________

## What Changes

In scope:

- move shared Docker autonomy runtime, GitLab validation runtime, external quality tool catalog,
  advisory planning, and quality inventory helpers into `di_effect_tooling.repo`
- thin script entrypoints to orchestration-only Typer CLIs that delegate to package canonical
  runtimes
- remove obsolete script-local shared helper modules once package surfaces own the behavior
- refresh generated quality inventory artifacts and regression coverage around the new canonical
  surfaces
- make MCP smoke/config resolution keep the current checkout root and `var/tools/mcp/` evidence
  paths when installed or user-level config payloads still point at another checkout
- preserve direct `python scripts/...` execution through correct bootstrap ordering

Out of scope:

- redesigning unrelated proof lanes or repository-wide governance documents
- changing hosted CI provider semantics beyond moving shared runtime logic to canonical package
  surfaces
- broad repository-wide section-governance reform outside the touched runtime and proof surfaces

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-boundary-loading`: change=repo-local scripts that need reusable runtime logic MUST
  delegate to package-owned canonical surfaces instead of importing other scripts as shared
  libraries; facet:lifecycle=runtime,validation; facet:surface=cli,docs;
  facet:execution=host,container; facet:consumer=agent,hybrid; facet:authority=repo-local
- `runtime-readiness`: change=Docker autonomy runtime probes, doctor/status actions, and GitLab
  validator readiness helpers MUST reuse shared package runtimes so host and container flows keep
  one readiness contract, and MCP smoke/evidence surfaces MUST bind to the active checkout root
  when launched inside a worktree or other recognizable checkout; facet:lifecycle=runtime,validation; facet:surface=cli,docs;
  facet:execution=host,container; facet:consumer=agent,hybrid; facet:authority=repo-local
- `proof-baseline`: change=quality inventory and advisory proof surfaces MUST reuse one canonical
  package-owned tool catalog and script-coverage runtime instead of script-private helper layers;
  facet:lifecycle=validation; facet:surface=cli,docs; facet:consumer=human,agent;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/smoke.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy_runtime_docker*.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/docker_ci_toolchain_status.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/gitlab_ci_validation_runtime.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/external_quality_tool_*.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_*.py`
  - `scripts/maintenance/manage_autonomy_runtime.py`
  - `scripts/maintenance/gitlab_ci_validation.py`
  - `scripts/maintenance/hosted_ci_validation.py`
  - `scripts/maintenance/style_opportunity_autopilot.py`
  - `scripts/run/run_ci_emulators.py`
  - `scripts/run/run_gitlab_ci_local.py`
  - `scripts/run/run_quality_advisory_audits.py`
  - `scripts/generate/generate_quality_tool_inventory.py`
  - `tests/unit/di_effect_tooling/test_mcp_smoke.py`
  - targeted unit tests under `tests/unit/di_effect_tooling/` and `tests/unit/scripts/`

- Interfaces, migrations, or operational risks:

  - direct script execution remains supported, but script-local shared helper modules are removed
    as canonical import targets
  - quality inventory generation now depends on package-owned canonical helpers and refreshed
    generated output
  - Docker runtime and GitLab validation flows now share package-owned readiness helpers across
    host and container entrypoints
  - MCP smoke now records readiness evidence under the active checkout's `var/tools/mcp/` tree
    even when an installed or user-level config still encodes another checkout root
