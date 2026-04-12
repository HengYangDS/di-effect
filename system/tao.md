# Tao -> Subject -> Transition -> Chronicle

## Purpose

This document is the human source text for the kernel.

Tao is not Chronicle, not a routing registry, not a projection surface, and not a rule list.

Tao is the source from which constitution, method, use, and evidence are judged.

The current repository still carries routing and compatibility surfaces such as
[`pivots.toml`](pivots.toml) and archived bootstrap-registry residue, but Chronicle is the only
truth anchor. Tao explains how to interpret and judge that truth; it does not replace it.

The current repository still carries routing and compatibility surfaces such as
[`pivots.toml`](pivots.toml) and archived bootstrap-registry residue, but Chronicle is the only
truth anchor. Tao explains how to interpret and judge that truth; it does not replace it.

## Kernel Compression

The machine kernel compresses to four anchors:

1. **Tao**: the source of judgment, compression, and optimization.
1. **Subject**: the governed semantic object.
1. **Transition**: the governed movement over one or more subjects.
1. **Chronicle**: the only judged truth stream.

`Constitution`, `Method`, `Use`, `Evidence`, `Pivot`, `Inscription`, and `Deep` remain working
grammar around the same kernel. They do not define separate machine centers.

The machine kernel compresses to four anchors:

## Constitution

Derived from Tao, the kernel constitution is:

1. One subject, one canonical owner, one executable proof closure.
1. Resolve before create.
1. Every accepted transition records a reuse decision: `reuse`, `extend`, `extract`, or `new`.
1. Repeated parallel explanations or implementations must converge, compact, or retire.
1. Local owner truth stays local.
1. Derived views are disposable and must be regenerated from canonical sources.
1. Exceptions are explicit, bounded, owned, justified, and expiring.
1. Repo-owned canonical local runtime services are Docker-first, including local PostgreSQL when it
   is required by a canonical stack.
1. Every accepted transition must keep kernel entropy non-increasing.
1. Every accepted transition must keep required safe-action context non-increasing.
1. Every repeated late failure must either move earlier or be justified as inherently late.

---

## Method

The operating verbs are:

- `resolve`: map path, subject, change, or intent to the minimum semantic closure.
- `construct`: create the smallest valid owner-truth skeleton for a governed change.
- `change`: mutate canonical owner truth or approved realization only.
- `prove`: execute the claim-attached proof closure.
- `derive`: regenerate affected projections.
- `verify`: enforce constitution and stage policy.
- `archive`: close the transition without polluting current truth.
- `evolve`: use chronicle evidence to compress the system and shorten feedback distance.

---

## Stage Preference

The preferred failure order is:

`scaffold -> edit -> commit -> push -> ci_fast -> ci_full -> scheduled`

Interpretation:

1. If a defect can be prevented by construction, do not defer it to a check.
1. If a defect can be detected statically on changed scope, do not defer it to repo-wide proof.
1. If a defect requires runtime, environment, or time-series context, keep it in later lanes.

---

## Success Measures

1. Governed changed paths resolve to exactly one subject cluster.
1. Active multi-owner subjects converge to zero.
1. Parallel implementations and parallel explanations trend downward over time.
1. Manual projection count decreases over time.
1. Late-detection distance decreases over time.
1. New actors can cold-start from generated capsules instead of repo-wide search.

---

## Working Grammar

- **Use** names the concrete owner, runtime, collaboration, and projection surfaces through which
  the kernel becomes operational.
- **Evidence** names proof, verification, judgment, and replay surfaces. Chronicle is the canonical
  memory stream inside Evidence.
- **Pivot** is the routing hinge that binds a path or intent to one governed subject closure.
- **Inscription** is the marked ref surface emitted from governed movement and carried by Chronicle.
- **Deep** is the unmanaged or recovery depth outside governed closure, measured through escape
  signals such as `returned_to_deep` and `escape_distance`.

These are useful reading terms, not peer truth centers.

______________________________________________________________________

## Constitution

Derived from Tao, the kernel constitution is:

1. One subject, one canonical owner, one executable proof closure.
1. Resolve before create.
1. Every accepted transition records a reuse decision: `reuse`, `extend`, `extract`, or `new`.
1. Repeated parallel explanations or implementations must converge, compact, or retire.
1. Local owner truth stays local.
1. Derived views are disposable and must be regenerated from canonical sources.
1. Exceptions are explicit, bounded, owned, justified, and expiring.
1. Repo-owned canonical local runtime services are Docker-first, including local PostgreSQL when it
   is required by a canonical stack.
1. Every accepted transition must keep kernel entropy non-increasing.
1. Every accepted transition must keep required safe-action context non-increasing.
1. Every repeated late failure must either move earlier or be justified as inherently late.

______________________________________________________________________

## Method

The operating verbs are:

- `resolve`: map path, subject, change, or intent to the minimum semantic closure.
- `construct`: create the smallest valid owner-truth skeleton for a governed change.
- `change`: mutate canonical owner truth or approved realization only.
- `prove`: execute the claim-attached proof closure.
- `derive`: regenerate affected projections.
- `verify`: enforce constitution and stage policy.
- `archive`: close the transition without polluting current truth.
- `evolve`: use chronicle evidence to compress the system and shorten feedback distance.

______________________________________________________________________

## Stage Preference

The preferred failure order is:

`scaffold -> edit -> commit -> push -> ci_fast -> ci_full -> scheduled`

Interpretation:

1. If a defect can be prevented by construction, do not defer it to a check.
1. If a defect can be detected statically on changed scope, do not defer it to repo-wide proof.
1. If a defect requires runtime, environment, or time-series context, keep it in later lanes.

______________________________________________________________________

## Success Measures

1. Governed changed paths resolve to exactly one subject cluster.
1. Active multi-owner subjects converge to zero.
1. Parallel implementations and parallel explanations trend downward over time.
1. Manual projection count decreases over time.
1. Late-detection distance decreases over time.
1. New actors can cold-start from generated capsules instead of repo-wide search.

______________________________________________________________________

## Working Grammar

- **Use** names the concrete owner, runtime, collaboration, and projection surfaces through which
  the kernel becomes operational.
- **Evidence** names proof, verification, judgment, and replay surfaces. Chronicle is the canonical
  memory stream inside Evidence.
- **Pivot** is the routing hinge that binds a path or intent to one governed subject closure.
- **Inscription** is the marked ref surface emitted from governed movement and carried by Chronicle.
- **Deep** is the unmanaged or recovery depth outside governed closure, measured through escape
  signals such as `returned_to_deep` and `escape_distance`.

These are useful reading terms, not peer truth centers.

______________________________________________________________________

## Chronicle Is The Only Truth

Chronicle is the only truth because it is the only layer that records governed execution as it
actually occurred.

The current repo already exposes this through `run_universal_gate`, which emits `kernel.chronicle`
rows carrying:

- `tao_ref`
- `transition_ids`
- `subject_ids`
- `pivot_ids`
- `principle_ids`
- `proof_set_ids`
- `inscription_refs`
- `returned_to_deep`
- `escape_distance`

That event stream is the authoritative record of whether a governed action stayed inside the kernel
or escaped toward Deep.

______________________________________________________________________

## What Is Not Truth

- archived bootstrap-registry snapshots are not truth. They are historical carry-over only.
- [`pivots.toml`](pivots.toml) is not truth. It is the active routing registry for Pivot semantics.
- [`inscription_ledger.toml`](inscription_ledger.toml) is not truth. It is a chronicle-derived
  reflection anchor.
- generated reports, projections, and scorecards are not truth. They are disposable views.

When any of those surfaces disagree with Chronicle, Chronicle wins.

---

## Current Boundary

Read the current system surfaces with this boundary in mind:

1. [`tao.md`](tao.md) carries Tao, constitution, method, and boundary guidance.
1. [`pivots.toml`](pivots.toml) expresses Pivot routing and reflection scopes.
1. historical bootstrap-registry payloads live only under
   [`archive/README.md`](archive/README.md), and they do not own the execution path.
1. [`inscription_ledger.toml`](inscription_ledger.toml) is a reflection anchor for inscriptions,
   not a replacement for Chronicle.
1. Chronicle remains the only truth anchor, currently referenced by the kernel through the
   chronicle JSONL path and the `kernel.chronicle` event model.

---

## Practical Reading Rule

When reconstructing intent:

1. read Tao for source, constitution, and method;
1. resolve the governed subject closure;
1. read Pivot for routing;
1. read Inscription for marked surfaces;
1. read Deep through escape signals; and
1. trust Chronicle over every other layer.

If a bootstrap snapshot disagrees with Chronicle, treat the snapshot as historical residue rather
than as the truth center.
