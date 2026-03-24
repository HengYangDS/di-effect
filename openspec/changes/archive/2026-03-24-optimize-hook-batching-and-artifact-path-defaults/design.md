# Design: Optimize hook batching and artifact path defaults

---

## Context

Changed-only hooks still pay avoidable latency when the target set is large, and several autonomy or opportunity workflows still encode artifact paths as ad hoc literals. The repository already has batching helpers and shared artifact-path defaults, but those capabilities are not enforced consistently.

---

## Goals / Non-Goals

**Goals:**

- Reduce local hook latency by batching changed Python targets at a stable package boundary.
- Make changed-only policy checks respect manifest-scoped target sets.
- Enforce shared artifact-path defaults instead of hard-coded `var/artifacts/...` literals.

**Non-Goals:**

- Redesign CI scheduling.
- Relax quality gates.
- Rework the Docker gate architecture.

---

## Decisions

- Batch changed Python targets by `packages/<name>` so file-scoped hook execution remains deterministic and avoids oversized analysis graphs.
- Teach manifest-aware checks to honor the changed-file set passed into changed-only hook runs.
- Add an explicit artifact-path defaults gate and migrate the affected autonomy or opportunity scripts to the shared defaults.

---

## Risks / Trade-offs

- [Risk] Coarser batching can miss some narrow fast paths. -> Mitigation: choose package-level batches as the stable compromise and verify latency improvement.
- [Risk] A new artifact-path gate can fail existing scripts unexpectedly. -> Mitigation: migrate the known offenders in the same change and validate through `run_policy`.

---

## Migration Plan

1. Update target batching and changed-only check resolution.
1. Migrate artifact-path literals to the shared defaults and wire the policy gate.
1. Measure hook latency and rerun the relevant quality checks.
