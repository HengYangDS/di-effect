# mcp-configuration-governance Specification

---

## Purpose

Tracked governance for MCP configuration composition, target adaptation, and export selection.

---

## Requirements

### Requirement: MCP Configuration Surfaces Have Single Responsibility

The repository MUST define MCP configuration truth in responsibility-specific tracked
surfaces so capability composition, concrete server ownership, target adaptation, and
runtime policy do not share the same owner.

#### Scenario: Maintainers can identify one surface per concern

- GIVEN a maintainer needs to change MCP profile composition, target export behavior,
  runtime policy, or concrete server ownership
- WHEN they determine which tracked MCP surface owns that change
- THEN capability/provider/profile/gate composition MUST live in
  [`assembly.toml`](../../../.config/tooling/mcp/assembly.toml)
- AND target-specific export rules MUST live in
  [`targets.toml`](../../../.config/tooling/mcp/targets.toml)
- AND runtime defaults, smoke probes, or host launcher normalization policy MUST live in
  [`runtime.toml`](../../../.config/tooling/mcp/runtime.toml)
- AND concrete server ownership MUST converge on one tracked catalog surface rather than
  being redefined inside target or runtime rules

#### Scenario: Host launcher normalization stays declarative

- GIVEN maintainers need to change which bare launcher commands receive Windows wrappers
  or which wrapper suffix is stripped on POSIX hosts
- WHEN they update MCP runtime policy
- THEN that policy MUST live in [`runtime.toml`](../../../.config/tooling/mcp/runtime.toml)
- AND local projection or install flows MUST consume the tracked runtime policy
- AND Python code MUST NOT be the only place where the managed launcher set is defined

### Requirement: Target Adaptation Is Declarative

Target-specific MCP payload adaptation MUST be derived from tracked target rules instead
of hardcoded client-specific Python branches.

#### Scenario: Local clients apply tracked compatibility rules

- GIVEN a rendered MCP payload contains an incompatible semantic `memory` server, a
  fallback `memory-lite` server, and a `desktop-commander` server
- AND the concrete `memory` or `memory-lite` payloads may carry server-level `_meta`
- WHEN the payload is adapted for an AI, Junie, or equivalent local-client target
- THEN the adaptation flow MUST read the tracked target rules
- AND it MUST preserve `desktop-commander`
- AND it MUST replace semantic `memory` with the declared fallback server payload
- AND it MUST drop concrete server `_meta` keys from the adapted local-client payload
- AND the resulting mutation MUST be explainable from tracked config rather than hidden in
  Python-only branches

### Requirement: Export Conflicts Stay Explicit

The MCP configuration model MUST distinguish capability slot selection, concrete server
identity, and exported server name so conflicts are modeled explicitly instead of relying
on implicit overlay order.

#### Scenario: Conflicting exported names require explicit modeling

- GIVEN two concrete server definitions can satisfy the same exported server name
- WHEN maintainers model those definitions in the MCP configuration governance layer
- THEN the concrete definitions MUST keep distinct identities
- AND the selected profile or target MUST choose the exported outcome explicitly
- AND implicit component override order MUST NOT be the only way to explain the selected
  export

### Requirement: Packaged Component Overlays Are Generated

Tracked packaged MCP component overlays MUST be materialized from the catalog SSOT rather
than hand-maintained as an independent truth surface.

#### Scenario: generated YouTrack shared overlays keep one transport shape

- GIVEN the tracked MCP catalog declares the shared YouTrack component overlay
- WHEN maintainers sync packaged and example YouTrack shared MCP payloads
- THEN the generated `mcp-remote` args MUST carry the canonical `YOUTRACK_MCP_URL`
- AND the Authorization header MUST be passed through the explicit `--header` arg
- AND the generated payload MUST NOT duplicate the same YouTrack transport values under an `env` block

### Requirement: Tracked Repo-Local MCP Projections Stay Portable

The repo-local MCP sync flow MUST write `.ai/mcp/mcp.json` as a portable, secret-safe
projection of the rendered local-client payload.

#### Scenario: Portability normalization preserves tracked local-client adaptation

- GIVEN target adaptation has already preserved `desktop-commander`, replaced semantic
  `memory` with the tracked local-client fallback, and removed concrete server `_meta`
- WHEN repo-local portability normalization runs
- THEN it MUST preserve the adapted server set
- AND it MUST NOT reintroduce stripped server `_meta`
- AND it MUST NOT restore semantic-memory-only env overrides

### Requirement: YouTrack MCP Projections Reuse The Canonical Env Contract

Tracked YouTrack MCP template variables, local env projections, and shared example payloads MUST
reuse the canonical YouTrack env contract instead of duplicating server-local YouTrack env
passthrough fields or string-concatenated endpoint derivation.

#### Scenario: local env sync derives canonical YouTrack aliases

- GIVEN repo-local env sync needs `YOUTRACK_MCP_URL` and `YOUTRACK_MCP_AUTH_HEADER`
- WHEN it derives those alias values for local tooling
- THEN it MUST use the shared YouTrack env resolver
- AND the rendered aliases MUST match the canonical local port contract

#### Scenario: shared YouTrack MCP payloads do not duplicate local passthrough env

- GIVEN maintainers sync the tracked MCP catalog, pkgdata overlay, or example JSON payloads for
  the shared YouTrack server
- WHEN those payloads are rendered
- THEN the YouTrack endpoint and authorization header MUST stay in the launcher args
- AND redundant server-local `env` passthrough fields for the same values MUST NOT be emitted

### Requirement: Shared Desktop Commander Payloads Preserve Launcher Download Guards

The tracked MCP catalog and its generated shared overlays MUST preserve required
server-local launcher env for `desktop-commander` so local-client projections do
not depend on ambient host setup to suppress Puppeteer download behavior.

#### Scenario: shared desktop-commander overlays keep the guarded launcher env

- GIVEN the tracked MCP catalog defines the shared `desktop-commander` server
- WHEN maintainers sync the packaged shared overlay and generated example JSON
- THEN the generated payloads MUST preserve the tracked
  `PUPPETEER_SKIP_DOWNLOAD=1` env block for `desktop-commander`
- AND the generated payloads MUST keep the tracked launcher version aligned with
  the catalog-owned server definition

#### Scenario: local-client render preserves the desktop-commander download guard

- GIVEN a local-client MCP render includes the shared `desktop-commander` server
- WHEN the payload is rendered for an AI, Junie, or equivalent local-client
  target
- THEN target adaptation MUST preserve the tracked `desktop-commander` env block
- AND operators MUST NOT need a second host-local override just to suppress the
  Puppeteer download path for that shared server
