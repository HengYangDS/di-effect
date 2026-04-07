# Tao-Pivot Kernel

## Purpose

`system/tao.md` is the human intent layer for the governance kernel.

It does not introduce a second source of truth. Active runtime truth compiles from
[`pivots.toml`](pivots.toml), [`profile.toml`](profile.toml), and
[`scripts/run/run_universal_gate.py`](../scripts/run/run_universal_gate.py).

This document explains the shared vocabulary and operating law that those machine-readable surfaces
encode.

---

## Core Commitments

1. Keep kernel entropy non-increasing.
1. Keep required safe-action context non-increasing.
1. Keep late-detection distance non-increasing.
1. Resolve governed scope before executing proof.
1. Keep exceptions explicit, bounded, owned, justified, and expiring.
1. Record plan, run, and proof outcomes in one chronicle that can reconstruct governance intent
   after failures.

---

## Kernel Vocabulary

- **pivot**: one semantic routing node that owns a governed scope and the attached proof,
  projection, and construction closure.
- **principle**: one normative rule applied across pivots and stages.
- **proof set**: one executable validation closure selected for a routed scope.
- **projection set**: one disposable derived view regenerated from canonical sources.
- **construction set**: one sanctioned scaffold used to create a valid owner-truth change.
- **chronicle**: one append-only governance event stream for plan, run, and proof events.
- **escape distance**: how far a defect was detected from the earliest stage that should have owned
  it.
- **returned to deep**: signal that execution escaped the governed path and fell back to manual or
  recovery behavior.

---

## Resolution Law

1. Start from changed paths, not from guessed narratives.
1. Resolve each governed path through the ordered pivot registry in [`pivots.toml`](pivots.toml).
1. Fail closed when a path resolves to zero or multiple pivots.
1. Expand the routed pivot into `prove`, `derive`, and `construct` closures.
1. Keep only the closures allowed by the current stage.
1. Emit the plan before execution.

This keeps routing deterministic, reviewable, and reconstructable after the fact.

---

## Stage Law

The preferred failure order is:

`scaffold -> edit -> commit -> push -> ci_fast -> ci_full -> scheduled`

Interpretation:

1. If a defect can be prevented by construction, do not defer it to a check.
1. If a defect can be detected statically on changed scope, do not defer it to repo-wide proof.
1. If a defect requires runtime, environment, or time-series context, keep it in later lanes.

The stage model is not a convenience ladder. It is the compression rule for moving repeated late
failures earlier.

---

## Chronicle Law

The chronicle exists so a later reader can answer five questions without replaying the entire repo
history:

1. What semantic scope was routed?
1. Which principles applied?
1. Which proof, projection, and construction sets were selected?
1. Whether execution stayed inside the governed path.
1. How far any failure escaped before it was detected.

In the current kernel, `run_universal_gate` emits chronicle events with a stable `tao_ref` pointing
to this document so the event stream always carries a human-readable interpretive anchor alongside
machine-readable routing data.

---

## Boundary Rules

- Tao is not owner truth. Owner truth stays in local domain surfaces.
- Tao is not a generated report. Derived views remain disposable.
- Tao does not replace OpenSpec, DocOS, RepoOS, MCP, or work-tracking truth.
- Tao states the operating law behind the kernel; machine authority still compiles from tracked
  registries and executable proof surfaces.

---

## Practical Use

Use this document when you need to interpret why the kernel routes or judges work the way it does:

1. Read [`charter.md`](charter.md) for the constitutional rules.
1. Read [`pivots.toml`](pivots.toml) for the active routing and proof registry.
1. Read [`profile.toml`](profile.toml) when auditing bootstrap-era claim bindings.
1. Read [`universal_gate_mvp.md`](universal_gate_mvp.md) for the rollout path of the compiled
   universal gate.

When the machine surfaces and this document appear to diverge, the tracked machine surfaces are the
active authority and Tao should be updated to match.
