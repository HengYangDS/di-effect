# Design: extend-agentic-dual-rail-execution-capsules

---

## Design Commitments

This change keeps the current-LTS shape intact:

```text
subject/profile -> contract -> transition plan -> runtime workcell -> evidence -> chronicle
```

The new layer is a capsule projection, not a new authority plane. Capsules are bounded terminal
objects for continuation; deeper context remains referenced by path or trace id.

## Phase Mapping

1. Long-run v2: extend checkpoints with status/next/capsule views and proof/closeout metadata.
1. Coordination: add one read-only status projection over worktrees, active OpenSpec changes, and
   latest long-run checkpoint.
1. Dual rail runtime: project transition run/workcell payloads into a compact context capsule.
1. External governance: stamp templates with agentic context that points to the same capsule path.
1. Quant capability: stamp scenarios with data-domain and adapter-gate metadata.
1. Agentic productionization: make role capsules and evidence gates visible before automatic
   continuation.

## Non-Authority Boundary

The added commands and views do not execute proofs, providers, subprocesses, mutations, rollback,
branch operations, block mode, or auto mode. They only expose bounded facts and recommendations for
the acting human or agent.
