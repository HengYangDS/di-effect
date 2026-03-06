---
name: di-effect-agentic-team-bootstrap
description: >-
  Bootstrap and operate a local multi-role agent workspace for di-effect using YouTrack + MCP +
  local skills with minimal manual setup. Use when setting up or refreshing team-style workflows
  with a 10-seat model (1 human PM + 9 agents: ARCH/DEV/QA/OPS/SECURITY/DOC/DATA/ANALYST/ML),
  installing MCP profile agentic-team, starting local YouTrack Docker stack, and generating role
  matrices/evidence discipline.
---

# di-effect Agentic Team Bootstrap

## Overview

Use this skill to initialize or refresh a role-based local agent team workflow in one pass.

______________________________________________________________________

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
1. Human PM (`yheng`) owns scope, priority, and acceptance.
1. Agent ARCH owns architecture decisions and dependency sequencing.
1. Agent DEV owns implementation and test/lint evidence.
1. Agent QA owns final verification and release readiness.
1. Agent OPS owns runtime/deploy reliability.
1. Agent SECURITY owns risk/vulnerability controls.
1. Agent DOC owns SSOT/doc knowledge capture.
1. Agent DATA owns data contracts/pipelines.
1. Agent ANALYST owns KPI/decision analysis.
1. Agent ML owns model pipeline and model risk controls.

______________________________________________________________________

## Decision Rules

- If YouTrack is not needed, use `$di-effect-mcp-profile-ops` with `agentic-memory` instead.
- If task focuses on code edits and validation gates, use `$di-effect-feature-delivery`.
- If task focuses on DECP-2 task lifecycle, use `$di-effect-decp2-coordination`.

______________________________________________________________________

## References

- Bootstrap commands and options:
  [references/bootstrap_reference.md](references/bootstrap_reference.md)
