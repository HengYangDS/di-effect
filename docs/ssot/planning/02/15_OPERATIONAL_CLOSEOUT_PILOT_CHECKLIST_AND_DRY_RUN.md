# Operational Closeout Pilot Checklist And Dry-Run

- **Status**: Transitional
- **Last Updated**: 2026-03-17
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

---

## Purpose

Define one deterministic pilot closeout checklist for the `operational_closeout` stage, including
required dry-run commands, expected evidence outputs, and rollback actions.

---

## Canonical Override

This pilot checklist is kept for migration closeout traceability. Current implementation authority:

- `docs/local-first-decoupling-blueprint/03_IMPLEMENTATION_PROGRAM_AND_LEGACY_ERASURE.md`
- `docs/local-first-decoupling-blueprint/06_W0_BASELINE_FREEZE_CONFLICT_MATRIX.md`

---

## Scope

- Covers the final pilot closure path for human plus multi-agent execution.
- Uses GitLab single-master work tracking and Docker-first runtime boundaries.
- Keeps IDE neutrality: JetBrains and VSCode operators follow the same checklist.

---

## Preconditions

- Branch is synchronized with remote and has no unintended dirty files.
- Provider boundary is ready:
  - `DI_EFFECT_GITLAB_URL`
  - `DI_EFFECT_GITLAB_TOKEN`
  - `DI_EFFECT_GITLAB_PROJECT_ID`
- Optional SpecFact drift pipeline:
  - if `DI_EFFECT_SPECFACT_REQUIRED=true`, drift report must exist at
    `var/artifacts/specfact/drift_report.json`.
- Rollout env overlay is available: `.config/env/tools/.env.tools.local`.

---

## Pilot Checklist

| Step  | Objective                                | Command                                                                                                                                           | Evidence                                                               |
| ----- | ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| PC-00 | Tools env structure contract check       | `python -m scripts.maintenance.sync_tools_env_local --check`                                                                                      | env sync metrics output                                                |
| PC-01 | Provider and authority readiness         | `python scripts/run/run_work_tracking_provider.py --provider gitlab --require-ready --mcp-profile agentic-team-gitlab`                            | provider readiness output                                              |
| PC-02 | Cutover stage dry-run orchestration      | `python -m scripts.maintenance.run_cutover_stage_rollout --fast --keep-going --capture-checkpoints --env-file .config/env/tools/.env.tools.local` | `var/artifacts/autonomy/cutover_stage_rollout_report.json`             |
| PC-03 | Drift remediation ownership sync dry-run | `python -m scripts.maintenance.sync_specfact_drift_gitlab`                                                                                        | `var/artifacts/specfact/drift_issue_sync.json`                         |
| PC-04 | Docs closeout baseline                   | `python -m scripts.run.run_doc_checks_fast`                                                                                                       | doc checks output and policy inventory snapshot                        |
| PC-05 | Final checkpoint capture                 | `python scripts/ops/capture_rollout_checkpoint.py --stage operational_closeout --status green --next-action "prepare closeout merge"`             | `var/evidence/rollout/checkpoints/` + `var/evidence/rollout/handoffs/` |

---

## Evidence Contract

Operational closeout pilot is valid only when all required artifacts exist:

- `var/artifacts/autonomy/cutover_stage_rollout_report.json`
- `var/artifacts/specfact/drift_issue_sync.json`
- env sync check output from `sync_tools_env_local --check`
- `var/evidence/rollout/checkpoints/operational_closeout.json`
- `var/evidence/rollout/handoffs/operational_closeout.md`

---

## Rollback Policy

If any mandatory step fails:

1. Stop rollout progression at current stage.
1. Restore from latest valid checkpoint under `var/evidence/rollout/checkpoints/`.
1. Resolve gate violations, rerun failed step, and regenerate evidence.

No compatibility fallback path is accepted for pilot closure.

---

## Completion Definition

The pilot is complete only when:

- all checklist steps are green;
- drift sync has owner and SLA mapping output;
- no legacy residue gates fail in cutover report;
- handoff artifacts contain exact next action for the release workflow.
