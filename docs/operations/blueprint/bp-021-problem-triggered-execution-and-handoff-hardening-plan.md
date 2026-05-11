---
Status: stable
Date: 2026-04-14
---

# Trigger-Based Execution Entry and Handoff Hardening Plan

- **Status**: Active
- **Last Updated**: 2026-03-24

## Goal

Under the policy of retiring cadence-based goals, upgrade daily governance from manually assembled
commands to an execution model where triggers launch the flow, every run leaves evidence, and the
record is recoverable.

This document covers two tracks:

1. Stage 1: a unified trigger-based execution entrypoint.
1. Stage 2: hardened checkpoint / handoff recoverability.

---

## Stage 1: Unified Trigger-Based Execution Entry

### Design

Add one unified entrypoint script:

`di-effect repo autonomy acceptance problem-triggered --trigger <type>`

Trigger types:

1. `code_change`
1. `control_plane_risk`
1. `high_risk_or_regression`

### Trigger Matrix

1. `code_change`

   - `di-effect docs check fast`
   - `di-effect policy run --mode fast --working-tree-scope`

1. `control_plane_risk`

   - `di-effect repo workflow reconcile --allow-drift`
   - `di-effect repo workflow projection --dry-run`
   - `di-effect repo temporal cycle --profile fast`

1. `high_risk_or_regression`

   - `di-effect repo workflow reconcile --allow-drift`
   - `di-effect repo workflow projection --dry-run`
   - `di-effect repo temporal cycle --profile fast`

### Evidence Contract

Unified outputs:

1. latest: `var/artifacts/autonomy/problem_triggered_acceptance/latest.json`
1. archive: `var/artifacts/autonomy/problem_triggered_acceptance/archive/`
1. index: `var/artifacts/autonomy/problem_triggered_acceptance/index.jsonl`

Core report fields:

1. `trigger`
1. `steps[*].command/exit_code/stdout_tail/stderr_tail`
1. `summary.status/failed_steps`
1. `next_actions`

---

## Stage 2: Checkpoint / Handoff Recoverability Hardening

### Pain Points

Historical handoffs were too template-heavy. Common failures included:

1. Missing evidence paths.
1. Missing executable recovery commands.
1. Empty blockers even when a step was red, leaving too little information to resume.

### Implementation

1. `capture_rollout_checkpoint` adds `--recovery-command` and renders the following handoff
   sections:

   - `Work Items`
   - `In Progress`
   - `Evidence References`
   - `Spec References`
   - `Recommended Commands`

1. When `run_cutover_stage_rollout` generates a stage handoff, it now:

   - injects a stage-specific rollback hint,
   - injects default recovery commands, and
   - writes `--blocked` plus failure-command recovery guidance for failed steps.

### Outcome Goal

1. Newly generated handoffs should be directly usable for recovery without extra log forensics.
1. Checkpoint JSON and handoff markdown should both contain synchronized evidence and action data.

---

## Acceptance Gates

1. Unit tests:

   - `test_run_problem_triggered_acceptance.py`
   - `tests/unit/di_effect_tooling/repo/commands/ops/test_capture_rollout_checkpoint.py`
   - `test_run_cutover_stage_rollout.py`

1. Documentation gate: `di-effect docs check fast`
1. Policy gate: `di-effect policy run --mode fast --working-tree-scope`

---

## Non-Goals

1. Do not restore weekly or monthly target systems.
1. Do not add a new private control-plane bypass.
1. Do not rewrite historical handoff files; the rule applies only to new artifacts.

---

## Live-Run Evidence (2026-03-20)

1. `code_change`

   - `di-effect repo autonomy acceptance problem-triggered --trigger code_change --run-id
     stage1_stage2_live_smoke`
   - Result: `status=pass`, `failed_count=0`

1. `control_plane_risk`

   - `di-effect repo autonomy acceptance problem-triggered --trigger control_plane_risk --run-id
     stage1_stage2_live_control_plane_risk`
   - Result: `status=pass`, `failed_count=0`

1. `high_risk_or_regression`

   - `di-effect repo autonomy acceptance problem-triggered --trigger high_risk_or_regression
     --run-id stage1_stage2_live_high_risk`
   - Result: `status=pass`, `failed_count=0`

Unified evidence paths:

1. `var/artifacts/autonomy/problem_triggered_acceptance/latest.json`
1. `var/artifacts/autonomy/problem_triggered_acceptance/index.jsonl`

---

## Incremental Live-Run Evidence (2026-03-21)

1. `code_change`

   - `di-effect repo autonomy acceptance problem-triggered --trigger code_change --run-id
     runmode_20260321_code_change`
   - Result: `status=pass`, `failed_count=0`

1. `control_plane_risk`

   - `di-effect repo autonomy acceptance problem-triggered --trigger control_plane_risk --run-id
     runmode_20260321_control_plane_risk`
   - Result: `status=pass`, `failed_count=0`

1. `high_risk_or_regression`

   - `di-effect repo autonomy acceptance problem-triggered --trigger high_risk_or_regression
     --run-id runmode_20260321_high_risk`
   - Result: `status=pass`, `failed_count=0`

Unified evidence paths:

1. `var/artifacts/autonomy/problem_triggered_acceptance/latest.json`
1. `var/artifacts/autonomy/problem_triggered_acceptance/index.jsonl`
