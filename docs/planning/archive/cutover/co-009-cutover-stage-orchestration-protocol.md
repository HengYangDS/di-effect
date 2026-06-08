---
Status: stable
Date: 2026-04-14
---

# Cutover Stage Orchestration Protocol

- **Status**: Archived
- **Last Updated**: 2026-03-17
- **Reference map**: [Planning Index](../../README.md)
- **Back**: [Enterprise Cutover Planning](../../README.md)
- **Owner**: Architecture Committee

## Purpose

Define one unattended execution entrypoint for closing all cutover stages with deterministic
evidence and per-stage recovery checkpoints.

---

## Canonical Override

This protocol remains as migration orchestration context. For current canonical program and cleanup
sequence, use:

- [`bp-004-implementation-program-and-residue-erasure.md`][ref-1]
- [`bp-007-w0-baseline-freeze-conflict-matrix.md`][ref-2]

---

## Entrypoint

```powershell
di-effect repo temporal cycle --profile unattended --fast
```

Full strict mode:

```powershell
di-effect repo temporal cycle --profile unattended
```

Explicit env source (recommended for unattended shells):

```powershell
di-effect repo temporal cycle --profile unattended --env-file .config/env/tools/.env.tools.local
```

---

## Stage Command Contract

| Stage ID               | Objective                               | Enforcement Surface                                                                   |
| ---------------------- | --------------------------------------- | ------------------------------------------------------------------------------------- |
| `baseline_alignment`   | OpenSpec/docs/compliance baseline       | tools env layout sync check, `check_spec_deltas`, docs fast checks, compliance report |
| `provider_readiness`   | Provider boundary productionization     | provider lock gate and workspace bootstrap dry-run                                    |
| `authority_lock`       | GitLab-first control-plane lock         | dual-master sentinel and workflow summary contract check                              |
| `runtime_enforcement`  | Docker-first boundary lock              | execution boundary check, agentic runtime contract check, and host-rejection sentinel |
| `docs_governance`      | Docs and policy orchestration readiness | DocOS rollout check and policy inventory lane                                         |
| `drift_control`        | Drift governance activation             | pipeline contract check, policy SSOT guard, and repo-native drift evidence lane       |
| `historical_erasure`   | Historical residue hard cleanup         | historical marker gate and no-backup-residue gate                                     |
| `operational_closeout` | Operational close                       | policy inventory snapshot and docs fast lane                                          |

---

## Evidence Contract

- Run report: `var/artifacts/autonomy/cutover_stage_rollout_report.json`
- Drift evidence report: `var/artifacts/openspec/spec_toolchain_probe.live.json`
- Stage checkpoints: `var/evidence/rollout/checkpoints/*.json`
- Stage handoffs: `var/evidence/rollout/handoffs/*.md`

Every stage is invalid if checkpoint or handoff for that stage is missing.

---

## Failure Policy

- Default is fail-fast.
- `--keep-going` is allowed only for diagnostic collection; stage closure still requires all failed
  steps to be green on rerun.
- Host-side CI pipeline invocation is expected to fail in `runtime_enforcement` host-rejection
  sentinel and is treated as a pass condition for Docker-first lock semantics.
- In `--fast` mode, `docs_governance` DocOS rollout check lane is warn-only (`exit 0/1` accepted) to
  avoid blocking progression on large historical doc-contract backlogs.
- In `--fast` mode, `drift_control` probe lane is diagnostic (`exit 0/1` accepted).
- In `--fast` mode, `historical_erasure` historical marker gate runs changed-only scope.
- In strict mode, `historical_erasure` runs full-scope with tests excluded to avoid fixture-text
  false positives (`--full-scope --exclude-tests`).
- Provider readiness checks consume the rollout env overlay unless `--no-env-file` is passed.
- Baseline alignment includes `sync_tools_env_local --check` to block silent env-structure drift.
- Drift evidence lane follows standard policy gate rules and fails on required gate violations.

---

## Completion Definition

Cutover stage orchestration is complete only when:

- rollout report `ok=true`;
- all executed stages have `status=green`;
- no checkpoint capture failures exist;
- no tracked backup or shim or deprecated historical markers are reported.

[ref-1]: ../../../operations/blueprint/bp-004-implementation-program-and-residue-erasure.md
[ref-2]: ../../../operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md
