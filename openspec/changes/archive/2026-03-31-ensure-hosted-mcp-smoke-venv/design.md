# Design: Ensure hosted MCP smoke venv

## Context

Current hosted smoke already routes through the repo-bootstrapped `scripts.run.run_mcp_smoke`
wrapper. The remaining gap is preparation: the repo-local config and MCP venv are governed runtime
prerequisites, but the hosted proof lane still relies on them being present implicitly.

______________________________________________________________________

## Decision

Prepare the hosted smoke lane explicitly in CI by:

- syncing repo-local MCP config with `scripts.sync.sync_local_mcp_config --ensure-venv`
- invoking the smoke wrapper with `--mcp-config .ai/mcp/mcp.json --ensure-venv`

This keeps the change inside `proof-lane-execution`: it is about how a hosted proof lane executes
reliably, not about a new MCP capability or a new runtime owner.

______________________________________________________________________

## Rejected Alternatives

### Keep hosted smoke on user-level AI config

Rejected because hosted CI should not depend on user-level local config semantics when a tracked
repo-local MCP config surface already exists.

### Ensure the venv inside YAML only and leave config sync implicit

Rejected because the config file and venv are coupled runtime prerequisites for the hosted smoke
lane. Keeping one implicit would preserve the same failure class.

### Depend on the branch-only `--use-repo-local-ai-config` flag

Rejected because that flag is not present on current `dev` without replaying a much larger
unintegrated runtime-projection change set.
