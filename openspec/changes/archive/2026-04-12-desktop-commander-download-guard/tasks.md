# Tasks: Preserve Desktop Commander Download Guard

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-12

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the change stays within the shared MCP catalog and generated
  overlay contract.
- [x] 0.2 Route the change to `mcp-configuration-governance`.
- [x] 0.3 Record proposal, design, and delta spec artifacts for the guarded
  launcher-env update.

______________________________________________________________________

## Implementation

- [x] 1.1 Update the shared `desktop-commander` catalog definition to
  `@wonderwhy-er/desktop-commander@0.2.38`.
- [x] 1.2 Preserve `PUPPETEER_SKIP_DOWNLOAD=1` in the shared catalog and synced
  generated MCP overlays.

______________________________________________________________________

## Validation

- [x] 2.1 Run MCP sync and assembly validation:
  `python -m scripts.sync.sync_mcp_pkgdata --check`,
  `python -m scripts.sync.sync_mcp_examples --check`, and
  `python -m di_effect_tooling.mcp validate-assembly --json`.
- [x] 2.2 Render the `agentic-team` payload and confirm the final
  `desktop-commander` server preserves `@wonderwhy-er/desktop-commander@0.2.38`
  plus `PUPPETEER_SKIP_DOWNLOAD=1`.
- [x] 2.3 Re-run commit hooks with the repo `.venv` on `PATH` and leave the
  change active until local closeout is ready.
