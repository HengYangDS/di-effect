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
- THEN capability/provider/profile/gate composition MUST live in `assembly.toml`
- AND target-specific export rules MUST live in `targets.toml`
- AND runtime defaults or smoke probes MUST live in `runtime.toml`
- AND concrete server ownership MUST converge on one tracked catalog surface rather than
  being redefined inside target or runtime rules

### Requirement: Target Adaptation Is Declarative

Target-specific MCP payload adaptation MUST be derived from tracked target rules instead
of hardcoded client-specific Python branches.

#### Scenario: Local clients apply tracked compatibility rules

- GIVEN a rendered MCP payload contains an incompatible semantic `memory` server and a
  `desktop-commander` server
- WHEN the payload is adapted for an AI, Junie, or equivalent local-client target
- THEN the adaptation flow MUST read the tracked target rules
- AND it MUST remove `desktop-commander`
- AND it MUST replace semantic `memory` with the declared fallback server payload
- AND the resulting mutation MUST be explainable from tracked config rather than hidden in
  Python-only branches

#### Scenario: Default targets preserve rendered payloads

- GIVEN a rendered MCP payload and a target with no declared mutations
- WHEN target adaptation runs for that target
- THEN the payload MUST preserve the rendered server set and values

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

### Requirement: Tracked Repo-Local MCP Projections Stay Portable

The repo-local MCP sync flow MUST write `.ai/mcp/mcp.json` as a portable, secret-safe
projection of the rendered local-client payload.

#### Scenario: Repo-local sync rewrites repo-owned local state into portable tracked output

- GIVEN repo-local MCP rendering resolves repo-root absolute command paths, repo-root
  absolute argument paths, repo-root absolute environment path values, and direct env
  secret values from local tooling env
- WHEN `scripts.sync.sync_local_mcp_config` writes `.ai/mcp/mcp.json`
- THEN repo-owned path values MUST be rewritten to repo-relative slash-separated tokens
- AND direct env keys owned by the MCP template contract MUST be replaced with tracked
  example-safe values rather than live local credentials
- AND non-repo external path values MAY remain unchanged
- AND the resulting projection MUST remain runnable from the repository root by the
  repo-local MCP flows

#### Scenario: Portability normalization preserves tracked local-client adaptation

- GIVEN target adaptation has already removed incompatible servers and replaced semantic
  memory with the tracked local-client fallback
- WHEN repo-local portability normalization runs
- THEN it MUST preserve the adapted server set
- AND it MUST NOT reintroduce removed servers
- AND it MUST NOT restore semantic-memory-only env overrides
