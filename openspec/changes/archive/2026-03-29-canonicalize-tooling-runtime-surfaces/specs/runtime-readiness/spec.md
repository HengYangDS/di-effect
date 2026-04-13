# Runtime Readiness Specification Delta

______________________________________________________________________

## ADDED Requirements

### Requirement: Canonical Runtime Readiness Helpers Are Shared Across Host And Container Flows

Docker autonomy runtime readiness and GitLab validation backend readiness MUST reuse shared
package-owned runtime helpers so host and container entrypoints observe the same readiness contract.

#### Scenario: Docker autonomy runtime actions share one readiness surface

- GIVEN `scripts.maintenance.manage_autonomy_runtime` runs a status, doctor, start, stop, or
  recover action
- WHEN it evaluates Docker runtime state
- THEN it MUST delegate to shared package-owned Docker runtime helpers
- AND readiness, service-status, and CI-toolchain probe semantics MUST come from those canonical
  helpers rather than script-local copies

#### Scenario: GitLab validation entrypoints share backend readiness checks

- GIVEN GitLab validation or CI emulation entrypoints need backend availability or command
  resolution
- WHEN they evaluate `glab` or `gitlab-ci-local` readiness
- THEN they MUST reuse the canonical package-owned GitLab validation runtime helpers
- AND host and container entrypoints MUST keep one backend-selection contract

### Requirement: MCP Smoke Readiness Binds Evidence To The Active Checkout Root

MCP smoke and readiness evidence surfaces MUST bind their repo-owned runtime directories to the
active checkout root when they run inside a recognizable checkout, even when a loaded installed or
user-level MCP config still encodes another checkout root.

#### Scenario: current checkout root wins over config-inferred root during smoke

- GIVEN an operator runs `python -m di_effect_tooling.mcp smoke` from an isolated worktree or
  other recognizable checkout
- AND a loaded MCP config can still infer another checkout root from `cwd` or `--root` args
- WHEN smoke resolves its repo root and runtime output locations
- THEN the explicit `--repo-root` value, when provided, MUST win first
- AND otherwise the current checkout root MUST win over config-inferred roots
- AND smoke evidence under `var/tools/mcp/` MUST be written under that active checkout root

#### Scenario: config-inferred root remains available outside a recognizable checkout

- GIVEN an operator runs MCP smoke outside a recognizable repository checkout
- AND the loaded MCP config can infer one repository root from `cwd` or `--root` args
- WHEN smoke resolves its repo root
- THEN it MAY use the config-inferred root
- AND that fallback MUST preserve existing non-checkout behavior
