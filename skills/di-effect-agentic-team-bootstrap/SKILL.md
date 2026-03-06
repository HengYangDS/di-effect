---
name: di-effect-agentic-team-bootstrap
description: Bootstrap and operate a local multi-role agent workspace for di-effect using YouTrack + MCP + local skills with minimal manual setup. Use when setting up or refreshing team-style workflows (PM/TechLead/Dev/QA), installing MCP profile agentic-team, starting local YouTrack Docker stack, and generating role matrices/evidence discipline.
---

# di-effect Agentic Team Bootstrap

## Overview

Use this skill to initialize or refresh a role-based local agent team workflow in one pass.

---

## Workflow

1. Prepare tool env file.
1. Ensure `.config/env/tools/.env.tools.local` exists and contains YouTrack MCP auth values.
1. Bootstrap local workspace.
1. Run `python -m scripts.ops.bootstrap_agentic_team_workspace`.
1. Use `--dry-run` first when validating a new machine/project.
1. Validate MCP profile and gates.
1. Confirm `agentic-team` install and gate pass for `plan/edit/validate/release`.
1. Materialize role matrix and evidence rules.
1. Confirm `var/tools/agents/team/role-matrix.json` is generated from template.
1. Operate by role contracts.
1. PM owns status transitions and closure evidence.
1. TechLead owns design decisions and dependency sequencing.
1. Dev owns implementation and test/lint evidence.
1. QA owns final verification and close signal.

---

## Decision Rules

- If YouTrack is not needed, use `$di-effect-mcp-profile-ops` with `agentic-memory` instead.
- If task focuses on code edits and validation gates, use `$di-effect-feature-delivery`.
- If task focuses on DECP-2 task lifecycle, use `$di-effect-decp2-coordination`.

---

## References

- Bootstrap commands and options:
  [references/bootstrap_reference.md](references/bootstrap_reference.md)
