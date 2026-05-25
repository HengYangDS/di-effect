# proof-lane-execution Delta

---

## MODIFIED Requirements

### Requirement: Hosted OpenSpec Smoke Retains Actionable Diagnostics

Hosted proof lanes that run repo-local OpenSpec MCP smoke MUST keep the smoke bounded while
preserving enough diagnostic evidence to distinguish runner scheduling failures from smoke runtime
timeouts.

#### Scenario: hosted OpenSpec smoke identifies timeout phase

- GIVEN hosted GitHub or GitLab policy reaches a runner and starts repo-local OpenSpec MCP smoke
- WHEN the OpenSpec MCP tool call exceeds its timeout budget
- THEN the smoke failure output MUST identify the `openspec` server, the timed-out phase, and the
  captured stderr log path
- AND the hosted policy lane MUST retain `var/tools/mcp/smoke` as an artifact with a non-hidden
  placeholder when the changed scope skipped smoke log generation
- AND the repo-local OpenSpec smoke tool call MUST use a timeout budget of at least 180 seconds for
  clean-runner `npx` cold-start behavior
