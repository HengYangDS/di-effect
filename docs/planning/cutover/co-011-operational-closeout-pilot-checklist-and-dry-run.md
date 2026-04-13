# Operational Closeout Pilot Checklist And Dry-Run

- **Status**: Transitional
- **Last Updated**: 2026-03-17
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

## Purpose

Define one deterministic pilot closeout checklist for the `operational_closeout` stage, including
required dry-run commands, expected evidence outputs, and rollback actions.

______________________________________________________________________

## Canonical Override

This pilot checklist is kept for migration closeout traceability. Current implementation authority:

- [`bp-004-implementation-program-and-legacy-erasure.md`](../../operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md)
- [`bp-007-w0-baseline-freeze-conflict-matrix.md`](../../operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md)

______________________________________________________________________

## Scope

- Covers the final pilot closure path for human plus multi-agent execution.
- Uses GitLab single-master work tracking and Docker-first runtime boundaries.
- Keeps IDE neutrality: JetBrains and VSCode operators follow the same checklist.

______________________________________________________________________

## Preconditions

- Branch is synchronized with remote and has no unintended dirty files.

- Provider boundary is ready:

  - `DI_EFFECT_GITLAB_URL`
  - `DI_EFFECT_GITLAB_TOKEN`
  - `DI_EFFECT_GITLAB_PROJECT_ID`

- Drift evidence pipeline:

- `var/artifacts/openspec/spec_toolchain_probe.live.json` must exist and report `status=pass`.

- Rollout env overlay is available: `.config/env/tools/.env.tools.local` (seed from
  [`.config/env/tools/.env.tools.example`](../../../.config/env/tools/.env.tools.example)).

- Command sources:
  [`sync_tools_env_local.py`](../../../scripts/maintenance/sync_tools_env_local.py),
  [`run_work_tracking_provider.py`](../../../scripts/run/run_work_tracking_provider.py),
  [`run_cutover_stage_rollout.py`](../../../scripts/maintenance/run_cutover_stage_rollout.py),
  [`run_spec_toolchain_probe.py`](../../../scripts/run/run_spec_toolchain_probe.py),
  [`run_doc_checks_fast.py`](../../../scripts/run/run_doc_checks_fast.py), and
  [`capture_rollout_checkpoint.py`](../../../scripts/ops/capture_rollout_checkpoint.py).

______________________________________________________________________

## Pilot Checklist

| Step  | Objective                           | Command                                                                                                                                           | Evidence                                                               |
| ----- | ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| PC-00 | Tools env structure contract check  | `python -m scripts.maintenance.sync_tools_env_local --check`                                                                                      | env sync metrics output                                                |
| PC-01 | Provider and authority readiness    | `python scripts/run/run_work_tracking_provider.py --provider gitlab --require-ready --mcp-profile agentic-team-gitlab`                            | provider readiness output                                              |
| PC-02 | Cutover stage dry-run orchestration | `python -m scripts.maintenance.run_cutover_stage_rollout --fast --keep-going --capture-checkpoints --env-file .config/env/tools/.env.tools.local` | `var/artifacts/autonomy/cutover_stage_rollout_report.json`             |
| PC-03 | Drift evidence dry-run              | `python -m scripts.run.run_spec_toolchain_probe --report-json var/artifacts/openspec/spec_toolchain_probe.live.json --continue-on-failure`        | `var/artifacts/openspec/spec_toolchain_probe.live.json`                |
| PC-04 | Docs closeout baseline              | `python -m scripts.run.run_doc_checks_fast`                                                                                                       | doc checks output and policy inventory snapshot                        |
| PC-05 | Final checkpoint capture            | `python scripts/ops/capture_rollout_checkpoint.py --stage operational_closeout --status green --next-action "prepare closeout merge"`             | `var/evidence/rollout/checkpoints/` + `var/evidence/rollout/handoffs/` |

______________________________________________________________________

## Evidence Contract

Operational closeout pilot is valid only when all required artifacts exist:

- `var/artifacts/autonomy/cutover_stage_rollout_report.json`
- `var/artifacts/openspec/spec_toolchain_probe.live.json`
- env sync check output from `sync_tools_env_local --check`
- `var/evidence/rollout/checkpoints/operational_closeout.json`
- `var/evidence/rollout/handoffs/operational_closeout.md`

______________________________________________________________________

## Rollback Policy

If any mandatory step fails:

1. Stop rollout progression at current stage.
1. Restore from latest valid checkpoint under `var/evidence/rollout/checkpoints/`.
1. Resolve gate violations, rerun failed step, and regenerate evidence.

No compatibility fallback path is accepted for pilot closure.

______________________________________________________________________

## Completion Definition

The pilot is complete only when:

- all checklist steps are green;
- drift sync has owner and SLA mapping output;
- no legacy residue gates fail in cutover report;
- handoff artifacts contain exact next action for the release workflow.
