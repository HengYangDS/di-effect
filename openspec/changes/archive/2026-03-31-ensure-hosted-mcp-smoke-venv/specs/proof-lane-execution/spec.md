# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Hosted OpenSpec Smoke Prepares Repo-Local MCP Runtime

Hosted proof lanes that run OpenSpec-sensitive MCP smoke MUST prepare the repo-local MCP runtime by
syncing the repo-local MCP config, ensuring the MCP venv, and invoking smoke against the tracked
repo-local MCP config file.

#### Scenario: GitHub Actions prepares repo-local MCP runtime before hosted smoke

- GIVEN the hosted GitHub Actions policy lane evaluates an OpenSpec-sensitive diff
- WHEN the OpenSpec MCP smoke step runs
- THEN the lane MUST run `python -m scripts.sync.sync_local_mcp_config --ensure-venv`
- AND it MUST run `python -m scripts.run.run_mcp_smoke --mcp-config .ai/mcp/mcp.json --ensure-venv --servers openspec`

#### Scenario: GitLab CI prepares repo-local MCP runtime before hosted smoke

- GIVEN the hosted GitLab policy lane evaluates an OpenSpec-sensitive diff
- WHEN the OpenSpec MCP smoke step runs
- THEN the lane MUST run `python -m scripts.sync.sync_local_mcp_config --ensure-venv`
- AND it MUST run `python -m scripts.run.run_mcp_smoke --mcp-config .ai/mcp/mcp.json --ensure-venv --servers openspec`

#### Scenario: Non-OpenSpec diffs do not force MCP runtime preparation

- GIVEN the hosted policy lane evaluates a diff outside the OpenSpec-sensitive scope
- WHEN the hosted policy lane runs
- THEN the repo-local MCP config sync and hosted smoke preparation MUST skip with the smoke step
- AND the remaining hosted proof lane MUST continue normally
