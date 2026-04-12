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

The provider status CLI MUST load the tracked work-tracking env overlay by default so readiness,
control-plane lock evaluation, and runtime probes observe one merged repository-local environment
contract.

#### Scenario: provider status CLI loads tracked env overlay by default

- GIVEN an operator runs `python -m scripts.run.run_work_tracking_provider` from a repository checkout
- AND `.config/env/tools/.env.tools.local` MUST contain valid YouTrack runtime values
- WHEN the provider status CLI evaluates readiness or runtime probes
- THEN it MUST load the tracked work-tracking env overlay unless `--no-env-file` is set
- AND control-plane lock evaluation, provider summaries, and runtime probes MUST use that merged environment consistently

#### Scenario: local YouTrack runtime values are canonicalized before readiness checks

- GIVEN the tracked local env contains `DI_EFFECT_YOUTRACK_PORT=8080`
- AND a stale local alias still points `YOUTRACK_MCP_URL` at `http://localhost:8081/mcp`
- AND `YOUTRACK_MCP_AUTH_HEADER` is empty or placeholder-shaped while the token is present
- WHEN repo-local work-tracking readiness helpers normalize the YouTrack env contract
- THEN they MUST canonicalize `DI_EFFECT_YOUTRACK_URL` to `http://localhost:8080`
- AND they MUST canonicalize `YOUTRACK_MCP_URL` to `http://localhost:8080/mcp`
- AND they MUST derive `YOUTRACK_MCP_AUTH_HEADER` from the token when needed
- AND provider status, runtime env overlays, and runtime probes MUST observe the same canonicalized values

### Requirement: YouTrack Smoke Diagnostics Explain Local HTTP Bridge Rejections

MCP smoke diagnostics MUST translate the `mcp-remote` non-HTTPS rejection for YouTrack into an
actionable repo-local readiness hint instead of leaving operators with raw stderr only.

#### Scenario: YouTrack smoke explains trusted local HTTP bridge rejection

- GIVEN `python -m di_effect_tooling.mcp smoke` captures stderr for the `youtrack` server
- AND stderr contains the `mcp-remote` message that non-HTTPS URLs are only allowed for localhost
  or when `--allow-http` is provided
- WHEN the smoke diagnostic layer renders the human-facing failure hint
- THEN the hint MUST explain that the endpoint is a non-local plain HTTP endpoint
- AND it MUST mention `--allow-http` for trusted local Docker hostnames such as
  `host.docker.internal`
- AND it MUST direct the operator to switch `YOUTRACK_MCP_URL` to `https://` or `localhost` when
  `--allow-http` is not intended
- AND it MUST point the operator to the captured stderr log path

### Requirement: YouTrack Runtime Readiness Uses One Canonical Env Resolver

Local YouTrack runtime readiness, env overlay loading, and proof scripts MUST resolve canonical
base URL, MCP URL, auth header, and runtime endpoint details through one shared typed YouTrack env
resolver.

#### Scenario: local loopback drift normalizes to the canonical tracked port

- GIVEN local YouTrack env inputs include `DI_EFFECT_YOUTRACK_PORT=8080`
- AND one local base URL or MCP URL still points at `localhost:8081`
- WHEN the shared YouTrack env resolver normalizes the env payload
- THEN it MUST treat `8080` as the canonical local runtime port
- AND it MUST return canonical local base and MCP URLs rooted at `8080`

#### Scenario: runtime probes consume typed YouTrack runtime details

- GIVEN a runtime probe, bootstrap path, or proof script needs the effective local YouTrack
  endpoint
- WHEN it resolves YouTrack runtime details
- THEN it MUST consume the shared typed YouTrack env config
- AND it MUST NOT reconstruct the endpoint contract through a separate script-local parser

#### Scenario: placeholder token and URL values still allow MCP-derived fallback

- GIVEN a YouTrack env payload contains placeholder token or base URL values
- AND MCP auth or MCP URL inputs contain concrete values
- WHEN the shared resolver is asked to apply fallback behavior
- THEN it MUST derive the missing token or base URL before canonicalization
- AND it MUST report whether fallback materially changed the env payload

### Requirement: Canonical Host Bootstrap Surfaces Share One Tracked Contract

The repository MUST drive contributor bootstrap, host-env diagnostics, and optional IDE alignment
from one tracked host environment contract instead of per-surface inline assumptions.

#### Scenario: host-env manager, bootstrap, and IDE sync reuse one contract

- GIVEN `.config/tooling/repo/host_env.toml` defines the canonical env name, Python minor,
  environment file, and manager candidates
- WHEN `python -m scripts.env.manage_host_env`,
  `python -m scripts.ops.bootstrap_local_workspace`, or
  `python -m scripts.sync.sync_pycharm_sdk` resolves the contributor baseline
- THEN each surface MUST reuse that tracked contract
- AND each surface MUST report or apply the same env name and Python minor
- AND optional IDE alignment MUST target that same host env instead of a script-local default

#### Scenario: bootstrap help defaults to the host contract and fences legacy recipes

- GIVEN an operator runs `python -m scripts.env.bootstrap_env` without selecting a legacy tool
- WHEN the bootstrap helper renders guidance
- THEN it MUST print the canonical host-env workflow first
- AND legacy `pip`, `uv`, `conda`, or `poetry` recipes MUST remain available only through
  `--tool legacy` or an explicit legacy tool key
- AND those compatibility recipes MUST NOT become the documented default contributor path

### Requirement: Governed Host Dependency Installs Reuse One Installer Surface

Governed contributor bootstrap and proof entry surfaces MUST install the tracked dependency groups
through one shared installer command instead of duplicating inline lockfile-selection logic.

#### Scenario: tracked CI and local shortcuts reuse the shared installer

- GIVEN a tracked CI template, justfile shortcut, or host bootstrap surface needs the dev baseline
  dependencies
- WHEN it installs the repository dependency group
- THEN it MUST call `python -m scripts.env.install_requirements`
- AND lock-required surfaces MUST pass `--require-lock`
- AND optional groups MUST remain additive on top of the canonical host env instead of creating a
  second contributor baseline

### Requirement: Local YouTrack Admin-Recovery Helpers Stay Docstring-Compliant

Policy-governed helper functions that implement local YouTrack admin-recovery verification or Hub API access MUST keep their docstrings aligned with the live function signature contract so runtime-recovery maintenance does not fail policy closure on documentation drift alone.

#### Scenario: admin-recovery helper docstrings drift from the lint contract

- GIVEN a change touches local YouTrack admin-recovery helpers under
  `packages/di-effect-tooling/src/di_effect_tooling/work_tracking/`
- WHEN pydoclint validates the touched recovery verification and Hub API modules
- THEN helper docstrings in those modules MUST satisfy the active repository
  docstring rules
- AND policy closure MUST fail until the helper documentation matches the live
  argument and return contract

#### Scenario: docstring-only recovery maintenance preserves runtime behavior

- GIVEN a change updates only helper docstrings in the local YouTrack
  admin-recovery verification and Hub API modules
- WHEN targeted pydoclint and full policy run after the update
- THEN the touched modules MUST pass the docstring gate
- AND the change MUST not require runtime behavior changes to the recovery flow
