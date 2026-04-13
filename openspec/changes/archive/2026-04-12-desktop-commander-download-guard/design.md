# Design: Preserve Desktop Commander Download Guard

______________________________________________________________________

## Context

The shared MCP catalog is the canonical owner for concrete server identity and
server-local launcher contract. This change touches one concrete server
definition, then carries that contract through generated pkgdata overlays and
generated example payloads.

The change is intentionally narrow: it does not alter target adaptation,
profile composition, or local-client export selection.

______________________________________________________________________

## Decisions

### 1. Keep the launcher guard in the catalog-owned server definition

`PUPPETEER_SKIP_DOWNLOAD=1` belongs on the `desktop-commander` server entry
itself because it is part of that concrete launch contract. Moving it into
target adaptation or host-local env setup would split ownership away from the
catalog SSOT.

### 2. Treat pkgdata and example JSON as generated projections only

The package resource JSON and `tools/mcp/*.example.json` remain materialized
outputs. The implementation updates the catalog first, then keeps both generated
layers synchronized so the shared contract stays explainable from one source.

### 3. Validate the rendered local-client payload directly

Because the affected server is consumed through local-client projections, the
change validates the rendered `agentic-team` payload in addition to sync and
assembly checks. That confirms target adaptation preserves the guarded server
env rather than stripping it during export.

______________________________________________________________________

## Alternatives Considered

- Put the env guard in `runtime.toml`:
  rejected because runtime policy owns launcher normalization and doctor policy,
  not server-local launcher contract.
- Put the env guard in target-specific adaptation:
  rejected because the server definition should stay portable across generated
  overlays and local-client render flows.
- Leave the version bump without an env contract:
  rejected because it would rely on ambient host state to avoid Puppeteer
  download behavior.

______________________________________________________________________

## Risks And Mitigations

- Risk: a future `desktop-commander` release changes the launcher env contract.
  Mitigation: keep the guard in tracked catalog truth and validate rendered
  payload plus launcher startup when the version changes.
