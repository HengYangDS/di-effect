---
name: di-effect-agent-workspace-bootstrap
description: Bootstrap and refresh the di-effect agent-workspace substrate from tracked provider/profile policy, role-matrix templates, local skills, and evidence discipline. Use when setting up the team workspace itself, validating provider/profile readiness as part of role-matrix bootstrap, or repairing role-matrix bootstrap guidance; do not use for ordinary feature work or standalone MCP profile maintenance. Bootstrap and refresh the di-effect dynamic agent-workspace substrate from tracked provider/profile policy, role-matrix templates, local skills, and evidence discipline. Use when setting up the team workspace itself, validating provider/profile readiness as part of role-matrix bootstrap, or repairing role-matrix bootstrap guidance; do not use for ordinary feature work or standalone MCP profile maintenance.
---

# di-effect Agentic Team Bootstrap

---

## Overview

Use this skill only to initialize or refresh the team-workspace substrate. Normal code, docs,
OpenSpec, MCP, or task-board work should route to the narrower skills after the substrate is
available.

---

## Authority Boundary

- This skill does not own task truth, peer state, directive truth, MCP composition facts, or work
  selection.
- Authority order is tracked policy and templates first, then runtime projections, then gates:
  `work_tracking.toml`, `assembly.toml`, role-matrix template, active directive JSON,
  `control-plane sync-state`, and profile/layout checks.
- Role-matrix and MCP outputs are projections. If they disagree with tracked policy, refresh or fix
  the tracked owner surface; do not preserve local projection drift.
- After bootstrap readiness is proven, stop using this skill for execution and switch to the skill
  that owns the changed surface.

---

## Workflow

1. Select the workspace mode from tracked policy.
1. Use `control_plane + agentic-memory` for local-first coordination.
1. Use `gitlab + agentic-team` only for explicit hosted projection.
1. Verify provider and MCP composition before refreshing local client projections.
1. Run provider status and the MCP render contract for the selected tuple.
1. Refresh repo-local MCP client projections only after the tuple is coherent.
1. Keep MCP pkgdata, examples, and local client configs in sync with tracked profile policy.
1. Materialize the role matrix from the tracked template.
1. Confirm `var/tools/control_plane/team/role-matrix.json` reflects
   `.config/tooling/control_plane/team/role-matrix.template.json`.
1. Operate by dynamic role activation.
1. Human (`yheng`) owns goals, constraints, and final trade-off decisions.
1. The coordinator owns orchestration: intake, clarification, dispatch, gate selection, and
   closeout.
1. Worker roles activate only when a task slice has a distinct primary artifact and evidence path.
1. Use role labels from the matrix (`spec`, `design`, `build`, `verify`, `ship`, `knowledge`,
   `guard`, `run`) as routing labels, not as fixed staffing requirements.
1. Poll `di-effect control-plane sync-state` after runtime projection changes and require
   `status=current` before relying on the substrate.
1. Stop when the workspace substrate is ready; hand subsequent work to the narrow skill that owns
   the actual change surface.

---

## Decision Rules

- If a documented MCP/bootstrap command does not resolve in the current command plane, do not keep
  using it as an operational instruction; either fix the command surface in a feature-delivery slice
  or use the decomposed provider, render-contract, sync, and role-matrix checks from the reference.
- If hosted work-tracking is not needed, use `$di-effect-mcp-profile-projection` with
  `agentic-memory` instead of `agentic-team`.
- If the task is only to render, inspect, sync, or debug an MCP profile, use
  `$di-effect-mcp-profile-projection`; this skill adds value only when profile readiness is coupled
  to workspace substrate, role-matrix, or provider bootstrap.
- If the question is "what should I work on next?" or "what are peers doing?", use
  `$di-effect-control-plane-task-coordination`; this skill must not answer from role-matrix or chat
  memory.
- If task focuses on code edits and validation gates, use `$di-effect-code-change-implementation`.
- If task focuses on control-plane task lifecycle, use `$di-effect-control-plane-task-coordination`.
- Retire this skill only if the role-matrix template and provider/profile bootstrap workflow are
  removed from tracked repo policy; otherwise keep it narrow and infrastructure-only.

---

## References

- Bootstrap commands and options:
  [references/bootstrap_reference.md](references/bootstrap_reference.md)
