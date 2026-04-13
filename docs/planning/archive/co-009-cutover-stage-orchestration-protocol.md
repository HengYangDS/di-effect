# Cutover Stage Orchestration Protocol

- **Status**: Transitional
- **Last Updated**: 2026-03-17
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

## Purpose

Define one unattended execution entrypoint for closing all cutover stages with deterministic
evidence and per-stage recovery checkpoints.

______________________________________________________________________

## Canonical Override

This protocol remains as migration orchestration context. For current canonical program and cleanup
sequence, use:

- [`bp-004-implementation-program-and-legacy-erasure.md`](../../operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md)
- [`bp-007-w0-baseline-freeze-conflict-matrix.md`](../../operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md)

______________________________________________________________________

## Entrypoint

```powershell
python -m scripts.maintenance.run_cutover_stage_rollout --fast
```

Full strict mode:

```powershell
python -m scripts.maintenance.run_cutover_stage_rollout
```

Explicit env source (recommended for unattended shells):

```powershell
python -m scripts.maintenance.run_cutover_stage_rollout --env-file .config/env/tools/.env.tools.local
```

______________________________________________________________________

## Stage Command Contract

| Stage ID               | Objective                               | Enforcement Surface                                                                   |
| ---------------------- | --------------------------------------- | ------------------------------------------------------------------------------------- |
| `baseline_alignment`   | OpenSpec/docs/compliance baseline       | tools env layout sync check, `check_spec_deltas`, docs fast checks, compliance report |
| `provider_readiness`   | Provider boundary productionization     | provider lock gate and workspace bootstrap dry-run                                    |
| `authority_lock`       | GitLab-first control-plane lock         | dual-master sentinel and workflow summary contract check                              |
| `runtime_enforcement`  | Docker-first boundary lock              | execution boundary check, agentic runtime contract check, and host-rejection sentinel |
| `docs_governance`      | Docs and policy orchestration readiness | DocOS rollout check and policy inventory lane                                         |
| `drift_control`        | Drift governance activation             | pipeline contract check, policy SSOT guard, and repo-native drift evidence lane       |
| `legacy_erasure`       | Legacy residue hard cleanup             | legacy marker gate and no-backup-residue gate                                         |
| `operational_closeout` | Operational close                       | policy inventory snapshot and docs fast lane                                          |

______________________________________________________________________

## Evidence Contract

- Run report: `var/artifacts/autonomy/cutover_stage_rollout_report.json`
- Drift evidence report: `var/artifacts/openspec/spec_toolchain_probe.live.json`
- Stage checkpoints: `var/evidence/rollout/checkpoints/*.json`
- Stage handoffs: `var/evidence/rollout/handoffs/*.md`

Every stage is invalid if checkpoint or handoff for that stage is missing.

______________________________________________________________________

## Failure Policy

- Default is fail-fast.
- `--keep-going` is allowed only for diagnostic collection; stage closure still requires all failed
  steps to be green on rerun.
- Host-side CI pipeline invocation is expected to fail in `runtime_enforcement` host-rejection
  sentinel and is treated as a pass condition for Docker-first lock semantics.
- In `--fast` mode, `docs_governance` DocOS rollout check lane is warn-only (`exit 0/1` accepted)
  to avoid blocking progression on large historical doc-contract backlogs.
- In `--fast` mode, `drift_control` probe lane is diagnostic (`exit 0/1` accepted).
- In `--fast` mode, `legacy_erasure` legacy marker gate runs changed-only scope.
- In strict mode, `legacy_erasure` runs full-scope with tests excluded to avoid fixture-text false
  positives (`--full-scope --exclude-tests`).
- Provider readiness checks consume the rollout env overlay unless `--no-env-file` is passed.
- Baseline alignment includes `sync_tools_env_local --check` to block silent env-structure drift.
- Drift evidence lane follows standard policy gate rules and fails on required gate violations.

______________________________________________________________________

## Completion Definition

Cutover stage orchestration is complete only when:

- rollout report `ok=true`;
- all executed stages have `status=green`;
- no checkpoint capture failures exist;
- no tracked backup or shim or deprecated legacy markers are reported.
