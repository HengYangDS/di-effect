# Tasks: Strip Local-Client Server Meta

______________________________________________________________________

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-04-11

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the change stays within `local-client` MCP target adaptation.
- [x] 0.2 Route the change to `mcp-configuration-governance`.
- [x] 0.3 Record lightweight proposal, design, and delta spec artifacts.

______________________________________________________________________

## Implementation

- [x] 1.1 Strip concrete server `_meta` keys during `local-client` target
  adaptation without changing non-local-client targets.
- [x] 1.2 Tighten render and sanitize tests so local-client projections reject
  surviving server `_meta`.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted MCP regression tests:
  `python -m pytest tests/unit/di_effect_tooling/test_mcp_targets.py tests/unit/scripts/test_check_mcp_render_contract.py tests/unit/di_effect_tooling/test_mcp_config.py tests/unit/scripts/test_sync_local_mcp_config.py --no-cov`
- [x] 2.2 Re-run commit hooks in the repo venv and close out
  `task/mcp-local-client-meta-strip` into `dev`.
