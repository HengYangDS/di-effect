---
Status: stable
Date: 2026-04-14
---

# Operational Closeout Pilot Checklist And Dry-Run

- **Status**: Transitional
- **Last Updated**: 2026-03-17
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

## Purpose

Define one deterministic pilot closeout checklist for the `operational_closeout` stage, including
required dry-run commands, expected evidence outputs, and rollback actions.

---

## Canonical Override

This pilot checklist is kept for migration closeout traceability. Current implementation authority:

- [`bp-004-implementation-program-and-residue-erasure.md`][ref-1]
- [`bp-007-w0-baseline-freeze-conflict-matrix.md`][ref-2]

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

- Drift evidence pipeline:
- `var/artifacts/openspec/spec_toolchain_probe.live.json` must exist and report `status=pass`.
- Rollout env overlay is available: `.config/env/tools/.env.tools.local` (seed from
  [`.config/env/tools/.env.tools.example`][ref-3]).
- Command sources: [`di-effect repo check runtime tools-state`][ref-4], [`provider.py`][ref-5],
  [`di-effect repo temporal cycle --profile unattended`][ref-6], [`toolchain_probe.py`][ref-7],
  [`di-effect docs check fast`][ref-8], and
  [`di-effect repo governance report handoff-recovery`][ref-9].

---

## Pilot Checklist

| Step  | Objective                           | Command                                                                                                                                   | Evidence                                                   |
| ----- | ----------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| PC-00 | Tools env structure contract check  | `di-effect repo check runtime tools-state`                                                                                                | env sync metrics output                                    |
| PC-01 | Provider and authority readiness    | `di-effect repo check runtime work-tracking provider-status --provider gitlab --require-ready --mcp-profile agentic-team`                 | provider readiness output                                  |
| PC-02 | Cutover stage dry-run orchestration | `di-effect repo temporal cycle --profile fast`                                                                                            | `var/artifacts/autonomy/cutover_stage_rollout_report.json` |
| PC-03 | Drift evidence dry-run              | `di-effect repo openspec check toolchain-probe --report-json var/artifacts/openspec/spec_toolchain_probe.live.json --continue-on-failure` | `var/artifacts/openspec/spec_toolchain_probe.live.json`    |
| PC-04 | Docs closeout baseline              | `di-effect docs check fast`                                                                                                               | doc checks output and policy inventory snapshot            |
| PC-05 | Final checkpoint capture            | `di-effect repo governance report handoff-recovery`                                                                                       | `var/evidence/rollout/handoffs/`                           |

---

## Evidence Contract

Operational closeout pilot is valid only when all required artifacts exist:

- `var/artifacts/autonomy/cutover_stage_rollout_report.json`
- `var/artifacts/openspec/spec_toolchain_probe.live.json`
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
- no residue gates fail in cutover report;
- handoff artifacts contain exact next action for the release workflow.

[ref-1]: ../../operations/blueprint/bp-004-implementation-program-and-residue-erasure.md
[ref-2]: ../../operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md
[ref-3]: ../../../.config/env/tools/.env.tools.example
[ref-4]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/tools_state.py
[ref-5]: ../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime/cli/provider.py
[ref-6]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout/assembly/cutover/projection.py
[ref-7]: ../../../packages/di-effect-tooling/src/di_effect_tooling/openspec/cli/toolchain_probe.py
[ref-8]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/cli/fast.py
[ref-9]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/reports/handoff_recovery.py
