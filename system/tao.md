# Tao -> Pivot -> Inscription -> Deep

## Purpose

This document is the human operating law for the kernel.

It is not the truth store.

The current repository still carries bootstrap and routing surfaces such as
[`pivots.toml`](pivots.toml) and [`profile.toml`](profile.toml), but Chronicle is the only truth
anchor. Tao explains how to read and judge that truth; it does not replace it.

---

## Truth Order

1. **Tao**: the law that constrains interpretation.
1. **Pivot**: the routing grammar that binds scope to governed action.
1. **Inscription**: the marked refs emitted, selected, or proposed from governed execution.
1. **Deep**: the unmanaged depth outside the governed path; escape is measured against it.
1. **Chronicle**: the only truth stream. Everything else is law, routing, residue, or reflection.

---

## What Each Layer Does

- **Tao** states the operating law: entropy should not increase, required context should not
  increase, and repeated late failures should move earlier.
- **Pivot** determines which governed closure applies to a path or scope.
- **Inscription** names the concrete marks attached to that governed movement, including
  inscription refs carried in chronicle events and proposed-inscription reflection outputs.
- **Deep** names the condition where execution falls out of governed closure into manual or
  recovery depth. In the current kernel this is observed through `returned_to_deep` and
  `escape_distance`.
- **Chronicle** records what actually happened: plan, proof, run, judgment, pivot ids, principle
  ids, proof ids, inscription refs, and escape signals.

---

## Chronicle Is The Only Truth

Chronicle is the only truth because it is the only layer that records governed execution as it
actually occurred.

The current repo already exposes this through `run_universal_gate`, which emits `kernel.chronicle`
rows carrying:

- `tao_ref`
- `pivot_ids`
- `principle_ids`
- `proof_set_ids`
- `inscription_refs`
- `returned_to_deep`
- `escape_distance`

That event stream is the authoritative record of whether a governed action stayed inside the kernel
or escaped toward Deep.

---

## What Is Not Truth

- [`profile.toml`](profile.toml) is not truth. It is bootstrap-era claim binding and compatibility
  residue still used by current routing code.
- [`pivots.toml`](pivots.toml) is not truth. It is the routing registry for Pivot semantics.
- [`inscription_ledger.toml`](inscription_ledger.toml) is not truth. It is a chronicle-derived
  reflection anchor.
- Generated reports, projections, and scorecards are not truth. They are disposable views.

When any of those surfaces disagree with Chronicle, Chronicle wins.

---

## Pivot Law

Pivot is the governed hinge, not the truth source.

Its job is:

1. bind scope to one routed semantic owner;
1. expose the relevant proof, derive, and construct closure;
1. keep routing reviewable; and
1. avoid ad hoc operator judgment where one tracked route should exist.

The active repository registry for this is [`pivots.toml`](pivots.toml).

---

## Inscription Law

Inscription is the marked form of governed movement.

In the current repo, inscriptions appear in two places:

1. directly in chronicle events as `inscription_refs`; and
1. indirectly in reflection surfaces such as the proposed-inscription report and the inscription
   ledger anchor.

An inscription is not free narrative. It is the named mark that lets Chronicle be searched,
replayed, and reflected without pretending that reflection itself is the truth source.

---

## Deep Law

Deep is where governed closure gives way to manual or recovery descent.

The kernel does not pretend Deep never happens. It measures it:

- `returned_to_deep = true` means the governed path did not hold.
- `escape_distance` measures how far detection slipped from the earliest stage that should have
  owned the failure.

Deep therefore is not a feature lane. It is the cost surface of escaped governance.

---

## Current Boundary

Read the current system surfaces with this boundary in mind:

1. [`charter.md`](charter.md) states constitutional rules.
1. [`pivots.toml`](pivots.toml) expresses Pivot routing and reflection scopes.
1. [`profile.toml`](profile.toml) remains bootstrap compatibility residue while the kernel still
   carries older claim-centric routing.
1. [`inscription_ledger.toml`](inscription_ledger.toml) is a reflection anchor for inscriptions,
   not a replacement for Chronicle.
1. Chronicle remains the only truth anchor, currently referenced by the kernel through the
   chronicle JSONL path and the `kernel.chronicle` event model.

Current execution is not fully converged to this law yet. In the present code path,
`system/tao.md` and `system/inscription_ledger.toml` still resolve through bootstrap
`kernel-governance` routing because `profile.toml` remains in the execution path. That residue is a
compatibility fact, not a truth claim.

---

## Practical Reading Rule

When reconstructing intent:

1. read Tao for law;
1. read Pivot for routing;
1. read Inscription for marked surfaces;
1. read Deep through escape signals; and
1. trust Chronicle over every other layer.

If a bootstrap surface such as `profile.toml` disagrees with Chronicle, treat the bootstrap surface
as residue that still needs convergence rather than as the truth center.
