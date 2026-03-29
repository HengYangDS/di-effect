---
name: di-effect-agentic-team-bootstrap
description: >-
  Bootstrap and operate a local multi-role agent workspace for di-effect using YouTrack + MCP +
  local skills with minimal manual setup. Use when setting up or refreshing team-style workflows
  with a 1 human + 1 coordinator + 6 core + 2 expansion seat model, installing MCP profile
  agentic-team, starting local YouTrack Docker stack, and generating role matrices/evidence
  discipline.
---

# di-effect Agentic Team Bootstrap

---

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
1. Operate by seat contracts (see [`rules/agents/coordination.md`](../../rules/agents/coordination.md)).
1. Human (`yheng`) owns goals, constraints, and final trade-off decisions via IDE chat.
1. Coordinator Agent owns orchestration: intake, clarify, model, project, dispatch, gate, close.
1. `spec` seat owns proposal, delta spec, acceptance semantics.
1. `design` seat owns design.md, ADR/DEC impact, boundary decisions.
1. `build` seat owns code/config implementation.
1. `verify` seat owns test evidence and acceptance verdict.
1. `ship` seat owns MR, pipeline, merge, release linkage.
1. `knowledge` seat owns DocOS diff, canonical docs, registry/catalog updates.
1. `guard` seat (expansion) owns policy/risk/compliance verdict when activated.
1. `run` seat (expansion) owns runtime evidence/smoke when activated.

---

## Decision Rules

- If YouTrack is not needed, use `$di-effect-mcp-profile-ops` with `agentic-memory` instead.
- If task focuses on code edits and validation gates, use `$di-effect-feature-delivery`.
- If task focuses on control-plane task lifecycle, use `$di-effect-control-plane-coordination`.

---

## References

- Bootstrap commands and options:
  [references/bootstrap_reference.md](references/bootstrap_reference.md)
