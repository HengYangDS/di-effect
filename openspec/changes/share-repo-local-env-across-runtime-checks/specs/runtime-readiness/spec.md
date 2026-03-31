# Runtime Readiness Specification Delta

---

## ADDED Requirements

### Requirement: Task Worktree Runtime Surfaces Reuse One Tracked Tools Env Overlay

Task-worktree runtime status, provider readiness, and MCP template rendering MUST resolve one
tracked repo-local tools env overlay before falling back to process-env-only evaluation.

#### Scenario: task worktree reuses the primary checkout local tools env overlay

- GIVEN a linked task worktree does not have its own `.config/env/tools/.env.tools.local`
- AND the primary checkout does have that tracked local tools env overlay
- WHEN a runtime status or readiness surface resolves repo-local tool env values
- THEN it MUST reuse the primary checkout local overlay
- AND it MUST NOT report provider keys as missing when that tracked overlay satisfies them

#### Scenario: MCP template rendering prefers tracked repo-local values over process env

- GIVEN the tracked repo-local tools env overlay and the process environment both define the same
  MCP template keys
- WHEN MCP template variables are rendered for that checkout
- THEN the tracked repo-local values MUST win
- AND process env MUST remain fallback-only for keys absent from the tracked overlay

#### Scenario: structured runtime status surfaces expose the applied provider env overlay

- GIVEN `python -m di_effect_cli.agents.cli status --json-lines` or
  `python -m scripts.run.run_work_tracking_provider --json-output` evaluates provider readiness
- WHEN the command resolves repo-local provider env values
- THEN the readiness checks MUST use that resolved overlay
- AND structured output MUST expose the applied provider env overlay for diagnostics

### Requirement: Direct Bearer Auth Keeps Local Auth Probe Advisory

Local YouTrack runtime readiness MUST treat auth-endpoint reachability as advisory when direct
bearer auth is already configured and the MCP endpoint itself is reachable.

#### Scenario: auth endpoint is unreachable but direct bearer auth is configured

- GIVEN a local YouTrack MCP endpoint is reachable
- AND the advertised auth endpoint is unreachable
- AND direct bearer auth is already configured through the resolved runtime env
- WHEN the runtime probe evaluates local readiness
- THEN `runtime_ready` MUST remain true
- AND the probe MUST report that auth readiness is advisory-only
- AND the detail output MUST explain that direct bearer auth keeps the auth probe non-fatal

#### Scenario: auth endpoint failure remains fatal without direct bearer auth

- GIVEN a local YouTrack MCP endpoint is reachable
- AND the advertised auth endpoint is unreachable
- AND direct bearer auth is not configured through the resolved runtime env
- WHEN the runtime probe evaluates local readiness
- THEN `runtime_ready` MUST be false
- AND the detail output MUST report the auth-endpoint failure
