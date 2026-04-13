---
id: CHG-20260401-work-tracking-provider-env-overlay-readiness
status: draft
owner: architecture-committee
date: 2026-04-01
summary: Make provider status checks load the tracked work-tracking env overlay by default.
links:
  spec: openspec/specs/runtime-readiness/spec.md
---

# Work-Tracking Provider Env Overlay Readiness

______________________________________________________________________

## Why

`scripts.run.run_work_tracking_provider` is the canonical provider readiness and runtime probe entrypoint, but it only read the live process environment. Local YouTrack workflows keep their runtime settings in `.config/env/tools/.env.tools.local`, so direct provider checks could report missing `DI_EFFECT_YOUTRACK_*` values even when the tracked local env override was already populated.

That mismatch makes `manage_youtrack_runtime doctor|recover` and direct provider checks disagree with the rest of the repo's work-tracking surfaces, which already support tracked env overlays and MCP token fallback.

______________________________________________________________________

## What Changes

In scope:

- Add `--env-file`, `--no-env-file`, and MCP auth token fallback flags to `scripts.run.run_work_tracking_provider`.
- Load the tracked work-tracking env overlay before readiness and runtime probes.
- Ensure the provider summary, control-plane lock evaluation, and runtime probe all use the same merged environment mapping.
- Add targeted unit coverage for the overlay pass-through behavior.

Out of scope:

- Changing YouTrack MCP protected-resource metadata emitted by the local server.
- Changing MCP smoke transport semantics or mcp-remote behavior.
- Changing work-tracking provider policy selection.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: change=provider status CLI MUST load the tracked work-tracking env overlay by default so direct readiness and runtime probes observe the same repo-local YouTrack env contract as adjacent runtime-manager and channel flows; facet:lifecycle=runtime; facet:surface=cli; facet:execution=host; facet:consumer=agent,hybrid; facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - `scripts/run/run_work_tracking_provider.py`
  - `tests/unit/scripts/test_run_work_tracking_provider.py`

- Interfaces, migrations, or operational risks:

  - Direct provider checks now default to `.config/env/tools/.env.tools.local` instead of process env only.
  - Operators can preserve the old process-env-only behavior with `--no-env-file`.
