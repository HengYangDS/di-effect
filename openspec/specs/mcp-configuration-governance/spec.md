# mcp-configuration-governance Specification

---

## Purpose

Tracked governance for MCP configuration composition, target adaptation, and export selection.

---

## Requirements

### Requirement: MCP Configuration Surfaces Have Single Responsibility

The repository MUST define MCP configuration truth in responsibility-specific tracked surfaces so
capability composition, concrete server ownership, target adaptation, and runtime policy do not
share the same owner.

#### Scenario: Maintainers can identify one surface per concern

- GIVEN a maintainer needs to change MCP profile composition, target export behavior, runtime
  policy, or concrete server ownership
- WHEN they determine which tracked MCP surface owns that change
- THEN capability/provider/profile/gate composition MUST live in
  [`assembly.toml`](../../../.config/tooling/mcp/assembly.toml)
- AND target-specific export rules MUST live in
  [`targets.toml`](../../../.config/tooling/mcp/targets.toml)
- AND runtime defaults, smoke probes, or host launcher normalization policy MUST live in
  [`runtime.toml`](../../../.config/tooling/mcp/runtime.toml)
- AND concrete server ownership MUST converge on one tracked catalog surface rather than being
  redefined inside target or runtime rules

#### Scenario: Host launcher normalization stays declarative

- GIVEN maintainers need to change which bare launcher commands receive Windows wrappers or which
  wrapper suffix is stripped on POSIX hosts
- WHEN they update MCP runtime policy
- THEN that policy MUST live in [`runtime.toml`](../../../.config/tooling/mcp/runtime.toml)
- AND local projection or install flows MUST consume the tracked runtime policy
- AND Python code MUST NOT be the only place where the managed launcher set is defined

### Requirement: Target Adaptation Is Declarative

Target-specific MCP payload adaptation MUST be derived from tracked target rules instead of
hardcoded client-specific Python branches.

#### Scenario: Local clients apply tracked compatibility rules

- GIVEN a rendered MCP payload contains an incompatible semantic `memory` server and a
  `desktop-commander` server
- WHEN the payload is adapted for an AI, Junie, or equivalent local-client target
- THEN the adaptation flow MUST read the tracked target rules
- AND it MUST preserve `desktop-commander`
- AND it MUST replace semantic `memory` with the declared fallback server payload
- AND the resulting mutation MUST be explainable from tracked config rather than hidden in
  Python-only branches

### Requirement: Export Conflicts Stay Explicit

The MCP configuration model MUST distinguish capability slot selection, concrete server identity,
and exported server name so conflicts are modeled explicitly instead of relying on implicit overlay
order.

#### Scenario: Conflicting exported names require explicit modeling

- GIVEN two concrete server definitions can satisfy the same exported server name
- WHEN maintainers model those definitions in the MCP configuration governance layer
- THEN the concrete definitions MUST keep distinct identities
- AND the selected profile or target MUST choose the exported outcome explicitly
- AND implicit component override order MUST NOT be the only way to explain the selected export

### Requirement: Packaged Component Overlays Are Generated

Tracked packaged MCP component overlays MUST be materialized from the catalog SSOT rather than
hand-maintained as an independent truth surface.

#### Scenario: generated compatibility-provider shared overlays keep one transport shape

- GIVEN the tracked MCP catalog declares the shared compatibility-provider component overlay
- WHEN maintainers sync packaged and example compatibility-provider shared MCP payloads
- THEN the generated `mcp-remote` args MUST carry the canonical compatibility-provider MCP URL alias
- AND the Authorization header MUST be passed through the explicit `--header` arg
- AND the generated payload MUST NOT duplicate the same compatibility-provider transport values
  under an `env` block

### Requirement: Tracked Repo-Local MCP Projections Stay Portable

The repo-local MCP sync flow MUST write `.ai/mcp/mcp.json` as a portable, secret-safe projection of
the rendered local-client payload.

#### Scenario: repo-local compatibility-provider template rendering prefers tracked local env values

- GIVEN tracked repo-local tools env files define compatibility-provider runtime values
- AND the ambient process environment still carries stale compatibility-provider aliases
- WHEN MCP template rendering resolves the repo-local compatibility-provider transport mapping
- THEN the rendered payload MUST prefer the tracked repo-local compatibility-provider values for
  provider-specific keys
- AND local sanitization MUST keep the explicit transport args
- AND local sanitization MUST NOT restore a duplicated compatibility-provider `env` transport block

#### Scenario: cross-platform scans ignore ignored host-local client projections

- GIVEN ignored host-local client projection roots such as `.ai/`, `.junie/`, `.claude/`, `.codex/`,
  `.vscode/`, `.idea/`, and `.history/` may contain workstation-specific MCP or IDE payloads
- WHEN the cross-platform portability gate performs a full scan or evaluates explicit changed-scope
  candidates
- THEN files under those ignored host-local roots MUST be out of scan scope
- AND tracked MCP templates, package data, examples, and docs MUST remain in scan scope

### Requirement: Compatibility-Provider MCP Projections Reuse The Canonical Env Contract

Tracked compatibility-provider MCP template variables MUST reuse the canonical
compatibility-provider env contract across local env projections and shared example payloads instead
of duplicating server-local compatibility-provider env passthrough fields or string-concatenated
endpoint derivation.

#### Scenario: local env sync derives canonical compatibility-provider aliases

- GIVEN repo-local env sync needs the compatibility-provider MCP URL and auth header aliases
- WHEN it derives those alias values for local tooling
- THEN it MUST use the shared compatibility-provider env resolver
- AND the rendered aliases MUST match the canonical local port contract

#### Scenario: shared compatibility-provider MCP payloads do not duplicate local passthrough env

- GIVEN maintainers sync the tracked MCP catalog, pkgdata overlay, or example JSON payloads for the
  shared compatibility-provider server
- WHEN those payloads are rendered
- THEN the compatibility-provider endpoint and authorization header MUST stay in the launcher args
- AND redundant server-local `env` passthrough fields for the same values MUST NOT be emitted

### Requirement: Repo-Local MCP Target Discovery Is Render-Free

Repo-local MCP tooling MUST be able to discover the config target paths for one checkout without
rendering MCP payloads.

#### Scenario: target path discovery avoids payload rendering

- GIVEN post-create or closeout tooling only needs repo-local MCP config target paths
- WHEN it asks the repo-local MCP projection module for those paths
- THEN the module MUST resolve the same explicit and default target specs used by sync flows
- AND it MUST deduplicate repeated target paths
- AND it MUST NOT invoke MCP payload rendering or payload sanitization

### Requirement: MCP Catalog Package Pins Track Registry-Compatible Latest Stable

Tracked MCP catalog package pins MUST use current stable package versions that are compatible with
their launcher type, and generated pkgdata and example overlays MUST remain projections of the
catalog SSOT.

#### Scenario: npm-backed MCP server pins are current

- GIVEN a tracked MCP server uses `npx` with an explicit package version
- WHEN maintainers refresh MCP package pins
- THEN the catalog version MUST match the current stable npm registry version unless a documented
  compatibility exception applies
- AND generated pkgdata and example overlays MUST contain the same package version

#### Scenario: uvx-backed MCP server pins are current

- GIVEN a tracked MCP server uses `uvx` with an exact Python package version
- WHEN maintainers refresh MCP package pins
- THEN the catalog version MUST match the current stable PyPI version unless a documented
  compatibility exception applies
- AND generated pkgdata and example overlays MUST contain the same package version

### Requirement: MCP Subject Closure Tools Are Fact Projections

MCP subject closure tools MUST be projections over generated repository facts and MUST NOT become a
new authority store.

#### Scenario: subject closure tools read DocOS generated facts

- GIVEN `docs/_meta/fact_ledger.json` is present
- WHEN `subject_resolve`, `subject_get`, `authority_chain`, or `proof_closure` is called
- THEN the MCP server MUST read generated fact-ledger subject closures
- AND it MUST return structured JSON rows
- AND missing or ambiguous subjects MUST be reported as structured misses rather than inferred from
  Markdown text
