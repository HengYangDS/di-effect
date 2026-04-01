# Runtime Readiness Specification

---

## Purpose

Runtime readiness, Docker-first assumptions, and doctor or probe controls.

---
## Requirements
### Requirement: Docker-First Runtime

All agent tools and services MUST be runnable via Docker Compose
without requiring local installation of tool-specific runtimes.

#### Scenario: Agentic toolchain startup

- GIVEN a clean Docker environment
- WHEN `docker compose -f tools/agentic/docker-compose.agentic-tools.yml up` runs using
  [`tools/agentic/docker-compose.agentic-tools.yml`](../../../tools/agentic/docker-compose.agentic-tools.yml)
- THEN all defined services start successfully

### Requirement: Temporal Runtime Doctor Poller Readiness Controls

Temporal runtime doctor MUST allow callers to set Temporal address and task-queue probe inputs together with minimum workflow and activity poller thresholds before reporting readiness.

#### Scenario: Explicit task-queue threshold is enforced

- GIVEN a runtime doctor invocation with an explicit Temporal address, task queue, and minimum poller thresholds
- WHEN observed workflow or activity poller counts fall below those thresholds
- THEN the doctor path MUST report the runtime as not ready
- AND the failure output MUST identify the threshold-driven poller shortfall

#### Scenario: Default invocation preserves current behavior

- GIVEN a runtime doctor invocation that does not pass the new probe controls
- WHEN the doctor path runs against a healthy deployment
- THEN readiness MUST continue to use the default probe behavior
- AND existing callers remain backward-compatible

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

### Requirement: YouTrack Runtime Manager Owns Doctor And Recovery Convergence

Local YouTrack doctor and recover actions MUST route through one runtime-manager path so readiness
gating and canonical admin-login convergence share the same authoritative implementation.

#### Scenario: tool-stack doctor resolves to the runtime-manager dry-run path

- GIVEN an operator runs `python -m di_effect_tooling.tools.stacks run youtrack doctor`
- WHEN the tool-stack command is resolved
- THEN it MUST launch `scripts.maintenance.manage_youtrack_runtime doctor`
- AND the runtime-manager MUST gate provider/runtime readiness before running the admin recovery
  dry-run report

#### Scenario: tool-stack recover stops when provider readiness fails

- GIVEN an operator runs `python -m di_effect_tooling.tools.stacks run youtrack recover`
- WHEN the provider/runtime readiness gate fails
- THEN the runtime-manager MUST return the failing status
- AND it MUST NOT run the admin recovery apply path

#### Scenario: package recovery module avoids script-only CLI runtime coupling

- GIVEN `di_effect_tooling.work_tracking.youtrack_admin_recovery` is imported by script or runtime
  entry surfaces
- WHEN repository policy or static quality gates validate that package module
- THEN the package module MUST NOT require script-only CLI runtime helpers for import or execution
- AND maintenance or script entrypoints that dispatch the recovery flow MUST reuse
  `di_effect_tooling.work_tracking.youtrack_admin_recovery`
- AND outer script surfaces MAY adapt CLI-specific output and argument handling around that package
  implementation
