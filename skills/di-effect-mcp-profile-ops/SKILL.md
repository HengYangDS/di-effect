---
name: di-effect-mcp-profile-ops
description: Install, render, inspect, and validate MCP profiles for di-effect using the di_effect_tooling.mcp CLI and inspector workflow. Use when configuring local MCP server stacks (default, docs-memory, agentic-memory, agentic-team, agentic-team-gitlab, data-platform), debugging profile merges, or running smoke/doctor checks.
---

# di-effect MCP Profile Ops

---

## Overview

Use this skill to configure MCP profiles consistently with repository overlays and validation
commands.

---

## Workflow

1. Select profile by task intent.
1. Use `default` for baseline SSOT/runbook workflows.
1. Use `docs-memory` or `agentic-memory` for richer docs + memory + skills flows.
1. Use `agentic-team` when YouTrack-backed role coordination is required.
1. Use `data-platform` (or alias `agentic-verify`) for live data checks.
1. Use `agentic-team-gitlab` when GitLab MCP integration is required.
1. Keep the legacy GitLab compatibility profile only for migration checks.
1. Install and render configuration.
1. Install selected profile into local client configs.
1. Render merged config to inspect effective servers before troubleshooting.
1. Verify runtime and server health.
1. Run `paths`, `list`, and `doctor` for quick diagnostics.
1. Run smoke checks and inspector workflow for contract confidence.
1. Keep runtime state under `var/tools/mcp/`.

---

## Decision Rules

- If only agent task coordination is needed, use `$di-effect-control-plane-coordination`.
- If MCP checks fail due environment/runtime issues, use `doctor --json` output as first triage
  artifact.

- Use strict inspector mode before handing profile changes to broader team workflows.

---

## References

- Profile and validation matrix:
  [references/profile_reference.md](references/profile_reference.md)
