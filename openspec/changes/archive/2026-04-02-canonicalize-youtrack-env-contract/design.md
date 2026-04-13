# Design: Canonicalize YouTrack Env Contract

______________________________________________________________________

## Context

This slice crosses two behavior families:

- runtime readiness and provider probing need one stable YouTrack endpoint contract; and
- MCP template or generated overlay flows need one stable transport projection contract.

Before this change, both families derived overlapping YouTrack values independently. The local
contract could therefore diverge between `DI_EFFECT_YOUTRACK_*` values, `YOUTRACK_MCP_*` values,
and generated `mcp-remote` payloads.

______________________________________________________________________

## Decisions

### Decision: `work_tracking.env_contract` becomes the canonical normalization owner

The shared helper now owns:

- local-port canonicalization;
- base-URL and MCP-URL convergence;
- bearer-header derivation from the token when the header is still a placeholder; and
- typed runtime endpoint details used by provider status and runtime probes.

This keeps provider status, runtime env overlays, runtime probes, and local env sync logic on one
contract instead of duplicating partial rules.

### Decision: MCP template rendering keeps existing precedence except for YouTrack keys

Most MCP template env keys keep the historical process-env precedence. For YouTrack-specific keys,
tracked repo-local env files win because `.config/env/tools/.env.tools.local` is the canonical
local runtime contract and must not be overridden by stale ambient process values during template
rendering.

### Decision: generated YouTrack shared overlays use explicit args, not duplicated env transport

The shared YouTrack overlay now passes the endpoint and auth header through explicit `mcp-remote`
args, including `--allow-http` for trusted local HTTP runtimes. The generated payload no longer
duplicates the same transport values under an `env` block, which makes packaged overlays, example
JSON, and local sanitization behavior align.

______________________________________________________________________

## Risks And Mitigations

- Risk: local workstations still carrying stale `8081` values may behave differently.
  Mitigation: canonicalization rewrites only local-host variants and preserves non-local managed
  endpoints.
- Risk: template rendering could accidentally change unrelated MCP env precedence.
  Mitigation: the repo-local override is limited to YouTrack-specific keys; other template env keys
  keep their existing behavior.
- Risk: this slice could sprawl back into the broader handoff branch.
  Mitigation: admin recovery, broad smoke changes, and provider-policy changes remain explicitly out
  of scope for this change.
