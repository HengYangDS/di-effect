# Proposal: Harden Repo-Local MCP Portability

______________________________________________________________________

## Why

The repository treats `.ai/mcp/mcp.json` as a repo-local rendered output rather than a
shared MCP truth surface, but the file is still scanned by the full-policy
cross-platform gate whenever it exists. The current repo-local sync flow renders a
concrete local-client payload and can serialize repo-root absolute paths plus live
direct-env credential values into that tracked projection.

That behavior creates two concrete problems:

- full policy fails on machine-specific absolute paths
- local secrets can bleed into a committed repo-local artifact

The sync flow needs a commit-safe projection that stays portable without changing the
user-home AI/Junie installation flows or weakening the cross-platform policy.

______________________________________________________________________

## What Changes

In scope:

- Normalize repo-owned command, argument, and environment path values written to
  `.ai/mcp/mcp.json` into repo-relative slash-separated tokens.
- Rewrite direct secret-bearing MCP env keys in the tracked repo-local projection to safe
  example values sourced from the tracked MCP/env contract.
- Add focused regression tests for repo-local MCP sync normalization.
- Keep the touched lint-baseline surfaces at zero exemptions instead of restoring waivers
  for this lane.

Out of scope:

- Changing user-home AI Assistant or Junie install payload behavior.
- Redesigning shared MCP target rules or packaged MCP templates.
- Adding new MCP servers, clients, or transports.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `mcp-configuration-governance`: change=tracked repo-local MCP projections written to
  `.ai/mcp/mcp.json` must stay portable, repo-relative, and secret-safe while remaining
  runnable from the repository root

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [scripts/sync/sync_local_mcp_config.py](../../../../scripts/sync/sync_local_mcp_config.py)
  - [tests/unit/scripts/test_sync_local_mcp_config.py](../../../../tests/unit/scripts/test_sync_local_mcp_config.py)
  - `rules/lint/baselines/pydoclint-baseline.json`
  - `rules/lint/baselines/ty-baseline.json`
  - `.ai/mcp/mcp.json`

- Interfaces, migrations, or operational risks:

  - Repo-relative MCP command and env path tokens assume repo-local execution keeps the
    repository root as the working directory.
  - Direct-env example values must stay sourced from tracked template/env SSOT so the
    repo-local projection does not drift from documented placeholder policy.
