# Governance Kernel Charter

## Purpose

The repository needs one semantic center, not one more semantic island.

[`system/`](README.md) exists to bind local truths, proofs, projections, and exceptions into one resolvable
kernel while leaving owner truth in its natural domain.

---

## Constitutional Rules

1. One claim, one canonical owner, one executable proof closure.
1. Local owner truth stays local.
1. Derived views are disposable and must be regenerated from canonical sources.
1. Exceptions are explicit, bounded, owned, justified, and expiring.
1. Every accepted transition must keep kernel entropy non-increasing.
1. Every accepted transition must keep required safe-action context non-increasing.
1. Every repeated late failure must either move earlier or be justified as inherently late.

---

## Operating Verbs

- `resolve`: map path, change, or intent to the minimum semantic closure.
- `construct`: create the smallest valid owner-truth skeleton for a governed change.
- `prove`: execute the claim-attached proof closure.
- `derive`: regenerate affected projections.
- `verify`: enforce kernel laws and stage policy.
- `archive`: close the transition without polluting current truth.
- `evolve`: use telemetry to compress the system and shorten feedback distance.

---

## Stage Law

The preferred failure order is:

`scaffold -> edit -> commit -> push -> ci_fast -> ci_full -> scheduled`

Interpretation:

1. If a defect can be prevented by construction, do not defer it to a check.
1. If a defect can be detected statically on changed scope, do not defer it to repo-wide proof.
1. If a defect requires runtime, environment, or time-series context, keep it in later lanes.

---

## Success Measures

1. Governed changed paths resolve to exactly one claim.
1. Active multi-owner claims converge to zero.
1. Manual projection count decreases over time.
1. Late-detection distance decreases over time.
1. New actors can cold-start from generated capsules instead of repo-wide search.
