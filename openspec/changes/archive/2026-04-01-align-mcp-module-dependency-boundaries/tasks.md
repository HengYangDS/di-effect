# Tasks: Align MCP module dependency boundaries

______________________________________________________________________

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Reproduce the MCP module dependency contract failures and confirm the affected scopes.

______________________________________________________________________

## Implementation

- [x] 1.1 Route MCP repo helper access through MCP runtime adapters instead of direct repo-support
  imports from MCP entrypoints.
- [x] 1.2 Keep MCP path reporting formatting-only and classify runbook inventory ownership under a
  declared repo policy scope.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted MCP and contract tests plus the module dependency contract check.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the MCP boundary fix is merged and the live specs stay synced.
