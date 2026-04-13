# Design: Speed up MCP render contract

______________________________________________________________________

## Context

The MCP render-contract checker validates three related surfaces in one run:

- rendered catalog component payloads
- rendered shared profile payloads
- rendered local-client target adaptation over those profile payloads

Before this round, each surface rebuilt substantial shared work. The checker repeatedly rendered the
same base template, repeatedly rendered the same component resources for profile exports, and
re-entered template-variable assembly for each render. Local profiling showed the dominant cost was
not contract validation logic itself but repeated repo-env and dotenv resolution reached through
`render_template_text()` and its template-variable helpers.

The governing invariant is unchanged: full policy mode must still validate every configured catalog
component, every contract profile, and every local-client adaptation outcome. The redesign only
removes redundant work inside one checker process.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- preserve current MCP render-contract findings while reducing repeated render and config-loading work
- keep full-mode and changed-only proof-surface boundaries unchanged
- reduce long-tail local-client adaptation cost by reusing already loaded target rules

**Non-Goals:**

- redesign MCP profile composition or target-adaptation semantics
- add a new multiprocessing or batching model for the checker

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>`
  - `openspec validate --changes`
  - `openspec archive <slug>`

- Repo-local extensions retained:

  - `scripts/checks/check_mcp_render_contract.py`
  - `di_effect_tooling.mcp.runtime.assembly`
  - `di_effect_tooling.mcp.runtime.catalog`
  - `di_effect_tooling.mcp.runtime.config`
  - `di_effect_tooling.mcp.runtime.targets`

- Rejected parallel workflow:

  - a new multi-process render lane, because this checker still had single-process structural waste
    available first

______________________________________________________________________

## Decisions

- Decision: build one render context per checker invocation.
  The checker should load assembly, target rules, repo root, and Python executable once and pass one
  explicit context through all catalog/profile/target validation steps.
- Decision: cache the rendered base template and component payloads.
  Base-template rendering and component-resource rendering are repeated inputs; the checker should
  render each unique input once and reuse the decoded payload.
- Decision: cache derived profile overlays and merged profile payloads.
  Profile validation and local-client validation both consume the same rendered profile content, so
  the checker should materialize each profile payload once per invocation.
- Decision: keep cache reuse local and mutation-safe.
  Exported server payloads should be deep-copied when composed into per-profile overlays, and
  target adaptation should continue to operate on a copied payload so cached renders remain stable.
- Decision: reuse loaded target rules explicitly.
  The checker should pass preloaded `McpTargetRules` into target adaptation instead of reloading the
  rules for every profile.

______________________________________________________________________

## Risks / Trade-offs

- Risk: cache reuse could accidentally alias mutable server payloads across profiles.
  Mitigation: deep-copy exported server payloads during overlay composition and rely on target-rule
  application to deep-copy adapted payloads.
- Risk: a broader cache lifetime could retain stale env-dependent values.
  Mitigation: keep the cache scoped to one checker invocation only.
- Risk: replacing the CLI helper path with checker-local composition could drift from tracked profile
  export semantics.
  Mitigation: drive overlay assembly from `McpAssembly.profile_exports()` and keep contract tests for
  export-name reuse and target-rule reuse.

______________________________________________________________________

## Migration Plan

- introduce a per-invocation render context and cache helpers
- replace repeated overlay resolution with assembly-driven cached composition
- pass preloaded target rules into local-client adaptation checks
- validate targeted pytest, Ruff, direct timing, and policy lanes before archive

______________________________________________________________________

## Open Questions

- None.
