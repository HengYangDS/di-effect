# Autonomy Foundation Rollout

- **Doc ID**: DOC-GUIDE-171
- **Status**: Active
- **Last Updated**: 2026-03-08
- **Owner**: Architecture Committee
- **Reference map**: [Guides - Reference](README.md)
- **Back**: [Guides - Reference](README.md)

## Purpose

Define executable autonomy foundation rollout lanes so human + agent collaboration can run as a
governed, Docker-only, continuously improving system.

______________________________________________________________________

## Stage Lanes

Baseline and Guardrails:

- Goal: Docker runtime must be healthy, orphan-free, and CI-emulation-ready.
- Entry:
  `just rollout-autonomy-baseline`
- Success:
  `manage_autonomy_runtime doctor --runtime auto --require-running --require-healthy`
  `--require-orphan-free --require-ci-emulation` returns 0.
- Failure handling:
  `just autonomy-host-runtime-residue-clean`, then `just autonomy-doctor`.

Opportunity Discovery:

- Goal: refresh refactor and skill opportunities from current telemetry.
- Entry:
  `just rollout-autonomy-opportunity-discovery`
- Success:
  artifacts refreshed under `var/artifacts/refactor/` and `var/artifacts/skills/`.

Refactor Planning Sync:

- Goal: move qualified refactor opportunities into governed task backlog.
- Entry:
  `just rollout-autonomy-refactor-sync`
- Success:
  `sync_refactor_opportunity_tasks --apply` creates/updates task board entries.

Architecture Abstraction:

- Goal: extract cross-file abstraction opportunities using graph + recommendation pipeline.
- Entry:
  `just rollout-autonomy-architecture-abstraction`
- Success:
  `graph_index.json` and `abstraction_recommendations.{json,md}` are generated.

Runtime and Matrix Verification:

- Goal: verify CI emulation and tox compatibility coverage (3.6-3.13) in Docker.
- Entry:
  `just rollout-autonomy-runtime-matrix`
- Success:
  CI emulators matrix passes and tox Docker matrix report is green.

Learning Loop:

- Goal: tune skill opportunity weights and sync evolved tasks.
- Entry:
  `just rollout-autonomy-learning-loop`
- Success:
  weights + opportunity task reports are refreshed without policy violations.

Governance Consistency:

- Goal: enforce collaboration and policy gates before concluding rollout.
- Entry:
  `just rollout-autonomy-governance-consistency`
- Success:
  collaboration gate + policy gate pass.

______________________________________________________________________

## Unified Execution

Run all stages sequentially:

```bash
just rollout-autonomy-foundation
```

Programmatic runner with report:

```bash
python -m scripts.maintenance.run_autonomy_foundation_rollout
python -m scripts.maintenance.run_autonomy_foundation_rollout --fast
```

Report:

- `var/artifacts/autonomy/autonomy_foundation_rollout_report.json`

______________________________________________________________________

## Rollback and Safety

- Runtime rollback:
  `just autonomy-stop` then `just autonomy-start`.
- Host runtime residue cleanup:
  `just autonomy-host-runtime-residue-check`, `just autonomy-host-runtime-residue-clean`.
- Destructive refactor must stay evidence-tagged:
  `just destructive-refactor-lane evidence_tag=<tag>`.

______________________________________________________________________

## Metrics

- Runtime health: running + healthy + orphan-free + ci-emulation-ready.
- Refactor cadence: discovered / synced / executed / reverted counts.
- Type and test parity: tox matrix pass rate across 3.6-3.13.
- Collaboration quality: open-hardening findings must be zero at governance consistency.
