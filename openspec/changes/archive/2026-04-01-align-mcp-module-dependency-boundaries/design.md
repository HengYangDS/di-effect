# Design: Align MCP module dependency boundaries

## Context

The failing contract report mixes one real presentation-layer leak with several stale ownership
declarations:

- `di_effect_tooling.cli.reporting.mcp_report_sections` imports MCP runtime path helpers directly
  even though the file is intended to stay formatting-only.
- `di_effect_tooling.mcp.__main__` and `di_effect_tooling.mcp.cli` legitimately need repo-root and
  PYTHONPATH helpers, but they should consume those helpers through the MCP runtime layer instead of
  importing repo support modules directly.
- MCP doctor also needs a work-provider runtime probe, but that detail belongs behind an MCP runtime
  adapter rather than as a direct `mcp.cli -> work_tracking` edge.
- `repo.runbook_registry_inventory` is a real repo-owned helper, but the contract table does not
  classify it under any module scope.

---

## Decision

1. Keep `cli.mcp_report_sections` presentation-only by passing pre-resolved config paths from
   `mcp.cli`.
1. Extend `mcp.runtime.bootstrap` with thin wrappers for repo-root and PYTHONPATH resolution so MCP
   entrypoints keep their dependency direction inside the MCP runtime surface.
1. Add one MCP runtime adapter module for work-provider runtime probes and permit the MCP runtime
   scope to depend on the work-tracking runtime probe helper.
1. Register `repo.runbook_registry_inventory` under the existing `repo.policy` scope because it
   reads a tracked governance inventory rather than providing generic path/bootstrap support.

---

## Consequences

- The broad `di-effect-tooling.cli` scope does not gain a new dependency on `mcp.runtime`.
- MCP entrypoints keep the same behavior, but their imports now match the declared runtime boundary.
- The module dependency contract check can reason about the runbook inventory helper as a typed
  repo-policy asset instead of an undefined same-assembly target.
