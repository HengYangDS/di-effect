# P0-P7 Autonomous Orchestration Protocol

- **Status**: Active
- **Last Updated**: 2026-03-09
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

---

## Purpose

Define one unattended execution entrypoint for closing phases P0 through P7 with deterministic
evidence and per-phase recovery checkpoints.

---

## Entrypoint

```powershell
python -m scripts.maintenance.run_p0_p7_rollout --fast
```

Full strict mode:

```powershell
python -m scripts.maintenance.run_p0_p7_rollout
```

Explicit env source (recommended for unattended shells):

```powershell
python -m scripts.maintenance.run_p0_p7_rollout --env-file .config/env/tools/.env.tools.local
```

---

## Phase Command Contract

| Phase | Objective                               | Enforcement Surface                                       |
| ----- | --------------------------------------- | --------------------------------------------------------- |
| P0    | OpenSpec/docs/compliance baseline       | `check_spec_deltas`, docs fast checks, compliance report  |
| P1    | Provider boundary productionization     | provider lock gate + workspace bootstrap dry-run          |
| P2    | GitLab-first control-plane lock         | dual-master sentinel + workflow summary contract sentinel |
| P3    | Docker-first boundary lock              | execution boundary check + host-rejection sentinel        |
| P4    | Docs and policy orchestration readiness | DocOS rollout check + policy inventory lane               |
| P5    | Drift governance activation             | pipeline contract check + policy SSOT guard               |
| P6    | Legacy residue hard cleanup             | legacy marker gate + no-backup-residue gate               |
| P7    | Operational close                       | policy inventory snapshot + docs fast lane                |

---

## Evidence Contract

- Run report:
  `var/artifacts/autonomy/p0_p7_rollout_report.json`
- Phase checkpoints:
  `var/state/rollout/checkpoints/*.json`
- Phase handoffs:
  `var/state/rollout/handoffs/*.md`

Every phase is invalid if checkpoint or handoff for that phase is missing.

---

## Failure Policy

- Default is fail-fast.
- `--keep-going` is allowed only for diagnostic collection; phase closure still requires all
  failed steps to be green on rerun.
- Host-side CI pipeline invocation is expected to fail in P3 host-rejection sentinel and is treated
  as a pass condition for Docker-first lock semantics.
- In `--fast` mode, P4 DocOS rollout check lane is warn-only (`exit 0/1` accepted) to avoid
  blocking operational phase progression on large historical doc-contract backlogs.
- In `--fast` mode, P6 legacy marker gate runs changed-only scope.
- In strict mode, P6 runs full-scope with tests excluded to avoid fixture-text false positives
  (`--full-scope --exclude-tests`).
- Provider readiness checks consume the rollout env overlay unless `--no-env-file` is passed.

---

## Completion Definition

P0-P7 is complete only when:

- rollout report `ok=true`;
- all executed phases have `status=green`;
- no checkpoint capture failures exist;
- no tracked backup/residual artifacts or shim/deprecated legacy markers are reported.
