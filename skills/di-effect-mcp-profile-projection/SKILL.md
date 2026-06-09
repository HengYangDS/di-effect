---
name: di-effect-mcp-profile-projection
description: Validate and refresh MCP profile projections for di-effect using the `di-effect` MCP render contract and workspace sync commands. Use when configuring local MCP profile stacks (default, docs-memory, agentic-memory, agentic-team, data-platform), debugging profile merges, or checking repo-local MCP client projections.
---

# DI Effect MCP Profile Projection

---

## Overview

Use this skill to configure MCP profiles consistently with repository overlays, render-contract
validation, and repo-local projection sync commands.

---

## Workflow

1. Select profile by task intent.
1. Use `default` for baseline SSOT/runbook workflows.
1. Use `docs-memory` or `agentic-memory` for richer docs + memory + skills flows.
1. Use `agentic-team` when GitLab-backed team coordination is required.
1. Use `data-platform` (or alias `agentic-verify`) for live data checks.
1. Keep work provider, runtime provider, and MCP profile aligned as one canonical tuple.
1. Delete historical second-authority surfaces, aliases, and forwarding layers instead of preserving
   split identity fallbacks.
1. Explain and, when needed, construct the selected profile payload through public `workspace mcp`
   commands before syncing client files.
1. Prove the profile before syncing local client projections.
1. Run the MCP render contract for the selected profile.
1. Compare the rendered contract against intended servers/providers before touching host configs.
1. Run pkgdata, example, and local-client projection sync checks.
1. Refresh repo-local client configs only after the rendered payload is coherent.
1. Use service-evidence checks when changed paths require MCP runtime proof.
1. Run `di-effect repo check governance work-tracking-convergence` when MCP/profile edits touch
   work-tracking or execution surfaces.
1. Keep runtime state under `var/tools/mcp/`.

---

## Decision Rules

- If only agent task coordination is needed, use `$di-effect-control-plane-task-coordination`.
- If MCP checks fail due environment/runtime issues, capture the failing render-contract or sync
  command as the first triage artifact.
- If a change removes or renames provider/profile surfaces, delete the retired surface in the same
  slice and validate convergence before closure.
- Stop before syncing host configs when the render contract fails, the rendered config selects
  unexpected servers, or provider/profile policy disagrees with work-tracking policy.

---

## References

- Profile and validation matrix: [references/profile_reference.md](references/profile_reference.md)
