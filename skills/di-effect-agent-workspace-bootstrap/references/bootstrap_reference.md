# Bootstrap Reference

---

## Contents

- [Current Bootstrap Tuple](#current-bootstrap-tuple)
- [Projection Boundary](#projection-boundary)
- [MCP Verification](#mcp-verification)
- [Role Matrix Materialization](#role-matrix-materialization)
- [Critical Inputs](#critical-inputs)
- [Stale Surface Rule](#stale-surface-rule)
- [Stop Conditions](#stop-conditions)

---

## Current Bootstrap Tuple

```bash
# Local-first workspace
di-effect repo check runtime work-tracking provider-status \
  --provider control_plane \
  --mcp-profile agentic-memory \
  --json-output

# Hosted projection workspace
di-effect repo check runtime work-tracking provider-status \
  --provider gitlab \
  --mcp-profile agentic-team \
  --allow-adapter-mode \
  --json-output
```

Treat `.config/tooling/repo/work_tracking.toml` as the provider/profile policy owner and
`.config/tooling/mcp/assembly.toml` as the MCP composition owner. A tuple is not ready until both
surfaces agree.

---

## Projection Boundary

Bootstrap may write or refresh local projections, but projections never become repository truth:

- `var/tools/control_plane/team/role-matrix.json`
- `var/artifacts/mcp/<profile>.mcp.json`
- repo-local MCP client configs
- `var/tools/control_plane/directive.json`

After changing any projection, poll:

```bash
AGENT_ID=<agent-id> di-effect control-plane sync-state --json-lines
```

Do not proceed until the selected agent reports `status=current`, `blocked=false`, and
`refresh_required=false`. Follow returned `followups` before using the workspace for execution.

---

## MCP Verification

```bash
di-effect repo check mcp render --profile agentic-memory
di-effect workspace mcp sync-pkgdata --check
di-effect workspace mcp sync-examples --check
di-effect workspace mcp sync-local-clients --check --profile agentic-memory

di-effect repo check mcp render --profile agentic-team
```

Refresh repo-local client projections only after provider status and the render contract match the
intended workspace mode:

```bash
di-effect workspace mcp sync-local-clients --profile agentic-memory
```

Use `--profile agentic-team` for `sync-local-clients` only when the current worktree is
intentionally operating as the GitLab projection workspace.

---

## Role Matrix Materialization

The runtime role matrix must be derived from the tracked template, not from chat-local role
assumptions.

- Template:
  [`.config/tooling/control_plane/team/role-matrix.template.json`][config-role-matrix-template]
- Runtime output: `var/tools/control_plane/team/role-matrix.json`
- Stable control surface: `1 human + 1 coordinator + N dynamic workers`
- Routing labels: `spec`, `design`, `build`, `verify`, `ship`, `knowledge`, `guard`, `run`

---

## Critical Inputs

- Local tool env override `.config/env/tools/.env.tools.local` should define only the provider
  variables actually used by the selected workflow. Bootstrap new workspaces from
  [`.config/env/tools/.env.tools.example`][config-tools-env-template].
- Provider/profile policy: [`.config/tooling/repo/work_tracking.toml`][config-work-tracking-policy]
- MCP profile composition:
  [`.config/tooling/mcp/assembly.toml`](../../../.config/tooling/mcp/assembly.toml)

---

## Stale Surface Rule

Do not treat any one-command bootstrap wrapper as a validated instruction unless `--help` and a dry
run both resolve in the current worktree. If either fails to import, record the command-plane
blocker and use the decomposed provider/MCP/role-matrix checks above until the command surface is
repaired.

---

## Stop Conditions

Stop using this skill once these are true:

- selected provider/profile tuple has status evidence
- selected MCP profile passes the render contract and local projection checks
- role matrix is materialized from the tracked template
- `sync-state` is current for the selected agent
- follow-on task scope routes to a narrower skill

[config-role-matrix-template]: ../../../.config/tooling/control_plane/team/role-matrix.template.json
[config-tools-env-template]: ../../../.config/env/tools/.env.tools.example
[config-work-tracking-policy]: ../../../.config/tooling/repo/work_tracking.toml
