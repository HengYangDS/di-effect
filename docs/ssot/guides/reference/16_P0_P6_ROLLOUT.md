# P0-P6 Autonomous Rollout

- **Doc ID**: DOC-GUIDE-171
- **Status**: Active
- **Last Updated**: 2026-03-04
- **Owner**: Architecture Committee
- **Reference map**: [Guides - Reference](README.md)
- **Back**: [Guides - Reference](README.md)

---

## Purpose

Define executable rollout lanes for P0-P6 so human + agent collaboration can run as a governed,
Docker-only, continuously improving system.

---

## Phase Lanes

P0 Baseline and Guardrails:

- Goal: Docker runtime must be healthy, orphan-free, and CI-emulation-ready.
- Entry:
  `just p0-baseline`
- Success:
  `manage_autonomy_runtime doctor --runtime auto --require-running --require-healthy`
  `--require-orphan-free --require-ci-emulation` returns 0.
- Failure handling:
  `just autonomy-host-runtime-residue-clean`, then `just autonomy-doctor`.

P1 Opportunity Discovery:

- Goal: refresh refactor and skill opportunities from current telemetry.
- Entry:
  `just p1-opportunity-discovery`
- Success:
  artifacts refreshed under `var/artifacts/refactor/` and `var/artifacts/skills/`.

P2 Destructive Refactor Planning Sync:

- Goal: move qualified refactor opportunities into governed task backlog.
- Entry:
  `just p2-destructive-lane-sync`
- Success:
  `sync_refactor_opportunity_tasks --apply` creates/updates task board entries.

P3 Architecture Abstraction:

- Goal: extract cross-file abstraction opportunities using graph + recommendation pipeline.
- Entry:
  `just p3-architecture-abstraction`
- Success:
  `graph_index.json` and `abstraction_recommendations.{json,md}` are generated.

P4 Runtime and Matrix Verification:

- Goal: verify CI emulation and tox compatibility coverage (3.6-3.13) in Docker.
- Entry:
  `just p4-runtime-and-matrix`
- Success:
  CI emulators matrix passes and tox Docker matrix report is green.

P5 Learning Loop:

- Goal: tune skill opportunity weights and sync evolved tasks.
- Entry:
  `just p5-learning-loop`
- Success:
  weights + opportunity task reports are refreshed without policy violations.

P6 Governance Consistency:

- Goal: enforce collaboration and policy gates before concluding rollout.
- Entry:
  `just p6-governance-consistency`
- Success:
  collaboration gate + policy gate pass.

---

## Unified Execution

Run all phases sequentially:

```bash
just p0-p6-rollout
```

Programmatic runner with report:

```bash
python -m scripts.maintenance.run_p0_p6_rollout
python -m scripts.maintenance.run_p0_p6_rollout --fast
```

Report:

- `var/artifacts/autonomy/p0_p6_rollout_report.json`

---

## Rollback and Safety

- Runtime rollback:
  `just autonomy-stop` then `just autonomy-start`.
- Host runtime residue cleanup:
  `just autonomy-host-runtime-residue-check`, `just autonomy-host-runtime-residue-clean`.
- Destructive refactor must stay evidence-tagged:
  `just destructive-refactor-lane evidence_tag=<tag>`.

---

## Metrics

- Runtime health: running + healthy + orphan-free + ci-emulation-ready.
- Refactor cadence: discovered / synced / executed / reverted counts.
- Type and test parity: tox matrix pass rate across 3.6-3.13.
- Collaboration quality: open-hardening findings must be zero at P6.
