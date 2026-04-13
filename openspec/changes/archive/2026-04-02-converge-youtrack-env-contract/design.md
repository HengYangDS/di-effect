# Design: Converge YouTrack Env Contract

______________________________________________________________________

## Context

The repo had already accumulated multiple YouTrack env interpretation paths:

1. env overlay helpers that derived token and URL fallbacks
1. runtime probes that reconstructed local endpoint details
1. bootstrap and sync scripts that rebuilt MCP alias values with string concatenation
1. tracked MCP examples that duplicated YouTrack env passthrough fields

Those paths were individually reasonable, but together they allowed local contract drift. The most
visible symptom was local `8080` versus `8081` disagreement, where one surface could treat `8081`
as canonical while another normalized Hub or MCP traffic back to `8080`.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Keep one public YouTrack env normalization entrypoint.
- Make local runtime readiness, MCP projections, and proof surfaces consume the same canonical
  base URL, MCP URL, auth header, and runtime host/port values.
- Preserve backward-compatible fallback behavior for placeholder token and URL inputs.
- Preserve historical `8081` local inputs as testable normalization cases without keeping `8081`
  as the tracked default contract.

**Non-Goals:**

- Changing provider authority or mutation semantics.
- Introducing a new runtime orchestration surface.
- Auto-rewriting persisted local YouTrack runtime data.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change converge-youtrack-env-contract`
  - `openspec/specs/runtime-readiness/spec.md`
  - `openspec/specs/mcp-configuration-governance/spec.md`

- Repo-local extensions retained:

  - `di_effect_tooling.work_tracking.env_contract` remains the package-owned home for env parsing
    and canonicalization rules.
  - MCP catalog/pkgdata/example sync still flows through the tracked repo-local MCP assembly and
    template tooling.
  - `check-module-layout`, `ruff`, and `check-spec-deltas` remain the enforcement gates for the
    package boundary, style, and change lifecycle.

- Rejected parallel workflow:

  - Keeping separate public helpers for token fallback, base URL derivation, and MCP URL
    derivation was rejected because it keeps normalization logic split across callers and invites
    another round of local drift.

______________________________________________________________________

## Decisions

- `resolve_youtrack_env_config()` is the single public YouTrack env parsing API.
  It owns env merging, placeholder fallback handling, canonical local runtime normalization, and
  readiness metadata.
- Old YouTrack helper names are no longer public API.
  Callers now consume the typed config rather than reassembling intermediate helper calls.
- The tracked local YouTrack contract converges on `DI_EFFECT_YOUTRACK_PORT=8080`.
  Local `8081` inputs remain valid as historical inputs, but the resolver normalizes local loopback
  host URLs back to the canonical port when the env contract says `8080`.
- MCP alias generation and tracked examples derive YouTrack values from the typed resolver.
  That keeps shared examples, pkgdata overlays, and local env synchronization on one contract.
- Provider and proof surfaces expose a redacted canonical YouTrack status payload.
  This keeps diagnostics useful without leaking raw secrets.

______________________________________________________________________

## Risks / Trade-offs

- Risk: removing older public helpers can break callers that import them directly.
  Mitigation: migration guidance and tests now assert the new public surface explicitly.
- Risk: local operators with persisted runtime state from a prior port contract can still observe
  stale Hub URLs.
  Mitigation: docs now state that persisted runtime state may need reset or migration when local
  Hub URLs stay pinned to an old port.
- Trade-off: the typed config object centralizes more env semantics in one module.
  Mitigation: downstream scripts become thinner, more consistent, and easier to validate.

______________________________________________________________________

## Migration Plan

- Keep existing environment variable names.
- Migrate internal callers to `resolve_youtrack_env_config()`.
- Keep explicit tests that cover placeholder fallback, canonical local-port normalization, and MCP
  projection synchronization.

______________________________________________________________________

## Open Questions

- Should a future closeout pass archive or further reduce historical `8081` messaging in
  human-facing error text once no persisted local state still references it?
